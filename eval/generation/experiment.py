"""Sequential immutable answer attempts; candidate/released scores stay separate."""
import json
from pathlib import Path
from eval.harness.core import score,aggregate,human_sample
from eval.harness.judge import prompt,validate_decision
from src.baseline.provider import sanitized_failure
from src.generation.cache import immutable_json
from src.generation.service import render
from src.ingest.review import digest,normalized_json


def judge_answer(model,question,output,registry):
    request=prompt(question,output,registry);raw=None
    try:
        raw=model.invoke(request['instructions'],request['data'])
        decision=validate_decision(json.loads(raw['text']),output,question)
        if len(decision.get('claim_support',[]))!=len(output['claims']): raise ValueError('Incomplete judge claim decisions')
        return {'decision':decision,'raw':raw,'prompt':request,'error':None}
    except Exception as exc:
        return {'decision':None,'raw':raw,'prompt':request,'error':sanitized_failure(exc)}


def candidate_output(output):
    claims=output.get('candidate_claims',[])
    # A successful generation followed by support rejection/failure remains a
    # distinct candidate, never a successful released answer.
    status='ok' if output.get('raw_generation') and output.get('verification_status') not in ('pipeline-error',) else output['status']
    return {**output,'claims':claims,'abstained':not claims,'status':status,
            'answer':render(claims,output.get('as_of','unknown'))}


def execute_case(question,adapter,judge,registry,path,configuration_sha256):
    path=Path(path);pin=digest(normalized_json(question))
    if path.exists():
        record=json.loads(path.read_text())
        if (record['question_sha256']!=pin or record['configuration_sha256']!=configuration_sha256
                or record['sha256']!=digest(normalized_json({k:v for k,v in record.items() if k!='sha256'}))):
            raise ValueError('Immutable generation attempt changed')
        return record
    output=adapter.answer({'question':question['question'],'as_of':question['as_of'],'evidence_budget':16})
    released=judge_answer(judge,question,output,registry) if output['status']=='ok' else {'decision':None,'error':None,'raw':None}
    candidate=candidate_output(output)
    if candidate['claims']==output['claims'] and candidate['status']==output['status']:
        candidate_judge={**released,'reused_released_judgment':True}
    else:
        candidate_judge=judge_answer(judge,question,candidate,registry) if candidate['status']=='ok' else {'decision':None,'error':None,'raw':None}
    record={'id':question['id'],'question_sha256':pin,'configuration_sha256':configuration_sha256,
            'output':output,'judgment':released,'candidate_judgment':candidate_judge,
            'score':score(question,output,registry,adapter.system_type,released['decision']),
            'candidate_score':score(question,candidate,registry,adapter.system_type,candidate_judge['decision'])}
    record['sha256']=digest(normalized_json(record));immutable_json(path,record)
    return record


def summarize(records,cases,adapter,manifest):
    scores=[r['score'] for r in records];candidate_scores=[r['candidate_score'] for r in records]
    required=set(human_sample(cases,scores))
    required.update(r['id'] for r in records if r['output'].get('verifier_flags') or r['output']['status']!='ok'
                    or r['judgment'].get('error') or r['candidate_judgment'].get('error')
                    or (r['judgment'].get('decision') or {}).get('uncertain'))
    types=sorted({q['primary_type'] for q in cases})
    strata={kind:aggregate([r['score'] for r in records if r['score']['stratum']==kind]) for kind in types}
    candidate_strata={kind:aggregate([r['candidate_score'] for r in records if r['candidate_score']['stratum']==kind]) for kind in types}
    generated=sum(len(r['output'].get('candidate_claims',[])) for r in records)
    rejected=sum(len(r['output'].get('rejected_claims',[])) for r in records)
    all_dated=[r for r in records if r['output']['status']=='ok']
    pending=sum(r['judgment']['decision'] is None for r in all_dated)
    temporal_n=sum(bool((r['judgment']['decision'] or {}).get('temporal_correct')) for r in all_dated)
    def tokens(audit,key):
        usage=(audit or {}).get('usage') or {}
        return usage.get(key)
    def total(values):
        return sum(values) if all(isinstance(v,(int,float)) and not isinstance(v,bool) for v in values) else None
    result={'kind':'Spec 006 generation evaluation; pending human review',
            'system_type':adapter.system_type,'config':adapter.config,'manifests':manifest,
            'case_ids':[q['id'] for q in cases], 'records_sha256':[r['sha256'] for r in records],
            'aggregate':aggregate(scores),'candidate_aggregate':aggregate(candidate_scores),
            'strata':strata,'candidate_strata':candidate_strata,
            'all_case_judged_date_correctness':{'numerator':temporal_n,'denominator':len(records),
                                              'value':None if pending or not records else temporal_n/len(records),'pending':pending},
            'verifier':{'candidate_claims':generated,'rejected_claims':rejected,'released_claims':sum(len(r['output']['claims']) for r in records),
                        'rejection_rate':rejected/generated if generated else None,
                        'support_failures':sum(bool((r['output'].get('support_audit') or {}).get('error')) for r in records),
                        'flagged_cases':sum(bool(r['output'].get('verifier_flags')) for r in records),
                        'generation_calls_in_recorded_attempts':sum(r['output']['generation_model_calls'] for r in records),
                        'support_calls_in_recorded_attempts':sum(r['output']['support_model_calls'] for r in records)},
            'usage':{'generation_input_tokens':total([tokens(r['output'].get('raw_generation'),'input_tokens') if r['output'].get('raw_generation') else 0 for r in records]),
                     'generation_output_tokens':total([tokens(r['output'].get('raw_generation'),'output_tokens') if r['output'].get('raw_generation') else 0 for r in records]),
                     'support_input_tokens':total([tokens((r['output'].get('support_audit') or {}).get('raw_support'),'input_tokens') if (r['output'].get('support_audit') or {}).get('raw_support') else 0 for r in records]),
                     'support_output_tokens':total([tokens((r['output'].get('support_audit') or {}).get('raw_support'),'output_tokens') if (r['output'].get('support_audit') or {}).get('raw_support') else 0 for r in records]),
                     'billed_cost':None},
            'human_review_required':sorted(required),'human_review_completed':False}
    result['logical_sha256']=digest(normalized_json(result));return result


def review_pack(batch,reports,records_by_system,cases_by_panel):
    lines=['# Spec 006 development calibration review','',
           'Review these actual model answers, withheld claims, support decisions and independent gold-judge scores.',
           'Approving existing gold does not approve these new model decisions. These are development cases, not held-out results.',
           'Check unsupported claims were blocked, supported claims were not wrongly blocked, gold judgments are reasonable, and coverage/date qualifications remain intact.',
           'Generation, support checking and judging use the same configured model; correlated mistakes remain possible. No legal-force certification.', '']
    for name,report in reports.items():
        lines += ['## '+name,'', 'Report hash: '+report['logical_sha256'],
                  'Released aggregate: '+json.dumps(report['aggregate']),
                  'Candidate aggregate: '+json.dumps(report['candidate_aggregate']), '']
        panel=name.split('/')[0];by_id={q['id']:q for q in cases_by_panel[panel]}
        required=set(report['human_review_required'])
        for record in records_by_system[name]:
            if report['manifests']['split']=='test' and record['id'] not in required:continue
            q=by_id[record['id']];o=record['output']
            lines += ['### '+q['id'],'', 'Question: '+q['question'],'As of: '+q['as_of'],
                      'Approved gold: '+q['gold_answer'],'Released answer: '+o['answer'],
                      'Output status: '+o['status']+'; verification: '+o['verification_status'],
                      'Released claims: '+json.dumps(o['claims'],ensure_ascii=False),
                      'Rejected claims: '+json.dumps(o.get('rejected_claims',[]),ensure_ascii=False),
                      'Verifier decisions: '+json.dumps((o.get('support_audit') or {}).get('checks',[]),ensure_ascii=False),
                      'Released judgment: '+json.dumps(record['judgment']['decision'],ensure_ascii=False),
                      'Candidate judgment: '+json.dumps(record['candidate_judgment']['decision'],ensure_ascii=False),
                      'Errors: '+json.dumps({'output':o.get('error'),'judge':record['judgment'].get('error'),'candidate_judge':record['candidate_judgment'].get('error')}),
                      'Supplied dated passages:','']
            for p in o.get('supplied_context',[]):
                lines += ['- '+p['id']+' ('+p['state']+'): '+p['text']]
            lines += ['']
    (Path(batch)/'owner-review.md').write_text('\n'.join(lines)+'\n')
