#!/usr/bin/env python3
"""One separate, resumable attempt for failed judges; never regenerate answers."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.generation.experiment import judge_answer,candidate_output,summarize,review_pack
from eval.generation.inputs import panel_inputs
from eval.harness.core import score
from src.baseline.provider import chat_model
from src.generation.cache import CachedModel,immutable_json
from src.ingest.review import digest,normalized_json
from scripts.run_generation_evaluation import code_hashes,check_calibration


def followup(question, original, model, registry, system):
    record=deepcopy(original)
    if original['judgment'].get('error'):
        record['judgment']=judge_answer(model,question,record['output'],registry)
    if original['candidate_judgment'].get('error'):
        if original['candidate_judgment'].get('reused_released_judgment'):
            record['candidate_judgment']={**record['judgment'],'reused_released_judgment':True}
        else:
            record['candidate_judgment']=judge_answer(model,question,candidate_output(record['output']),registry)
    record['score']=score(question,record['output'],registry,system,record['judgment']['decision'])
    record['candidate_score']=score(question,candidate_output(record['output']),registry,system,record['candidate_judgment']['decision'])
    record['followup_original_sha256']=original['sha256']
    record['sha256']=digest(normalized_json({k:v for k,v in record.items() if k!='sha256'}))
    return record


def render_followup_review(target, original_batch, reports, records, cases, new_cases=None):
    # Review every originally required case even if its failed judge is now fixed.
    selected=deepcopy(reports)
    for name,report in selected.items():
        if new_cases is not None:
            report['human_review_required']=[c['id'] for c in new_cases if c['system']==name]
            continue
        previous=json.loads((original_batch/name/'report.json').read_text())
        report['human_review_required']=sorted(set(report['human_review_required'])|set(previous['human_review_required']))
    review_pack(target,selected,records,cases)
    return {name:r['human_review_required'] for name,r in selected.items()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--batch',type=Path,required=True)
    parser.add_argument('--name',default='judge-followup-v1');parser.add_argument('--output',type=Path)
    parser.add_argument('--review-new-only',action='store_true');args=parser.parse_args()
    batch=args.batch.resolve()
    if not batch.is_relative_to((ROOT/'results/runs').resolve()):raise ValueError('Local batch required')
    original_summary=json.loads((batch/'execution-summary.json').read_text())
    freeze=json.loads((ROOT/'docs/generation-implementation.json').read_text())
    if code_hashes()!=freeze['source_sha256']:raise ValueError('Frozen implementation changed')
    check_calibration(json.loads((ROOT/'docs/reviews/generation-calibration-owner.json').read_text()),freeze['configuration_sha256'])
    base=chat_model()
    if base.config!=freeze['model']:raise ValueError('Frozen model changed')
    if Path(args.name).name!=args.name or args.name in ('.','..'):raise ValueError('Simple follow-up directory name required')
    output=(args.output or ROOT/'results/generation-test-judge-followup.json').resolve()
    if not output.is_relative_to((ROOT/'results').resolve()):raise ValueError('Summary must stay under results/')
    target=batch/args.name
    approval_path=ROOT/'docs/reviews/generation-heldout-owner.json'
    if approval_path.exists():
        approval=json.loads(approval_path.read_text())
        if approval.get('reviewed_batch')==str(target.relative_to(ROOT)):raise ValueError('Preserve owner-approved follow-up pack')
    if args.review_new_only:
        if not approval_path.exists() or approval.get('status')!='approved' or approval.get('reviewed_batch')!=str(batch.relative_to(ROOT)):
            raise ValueError('Prior batch must have owner approval before delta-only review')
        if digest((batch/'owner-review.md').read_text())!=approval['review_pack_sha256']:raise ValueError('Approved pack changed')
        for name,sha in approval['report_sha256'].items():
            if json.loads((ROOT/name).read_text())['logical_sha256']!=sha:raise ValueError('Approved report changed')
    if output.exists() and json.loads(output.read_text())['batch']!=str(target.relative_to(ROOT)):
        raise ValueError('Use a separate summary for a new follow-up')
    target.mkdir(exist_ok=True)
    manifest={'split':'test','configuration_sha256':freeze['configuration_sha256'],
              'kind':'Conditional failed-judge follow-up; original answers and pipeline failures unchanged'}
    if not (target/'batch.json').exists():immutable_json(target/'batch.json',manifest)
    model=CachedModel(base,target/'model-cache');panels={};reports={};records_by_system={};cases_by_panel={};changed=[]
    for name in original_summary['systems']:
        panel_name,mode=name.split('/')
        if panel_name not in panels:panels[panel_name]=panel_inputs(panel_name)
        panel=panels[panel_name];questions={q['id']:q for q in panel['gold']}
        original_report=json.loads((batch/name/'report.json').read_text());records=[];cases=[]
        for identity in original_report['case_ids']:
            q=questions[identity];cases.append(q)
            original=json.loads((batch/name/'attempts'/(digest(identity)+'.json')).read_text())
            if original['sha256']!=digest(normalized_json({k:v for k,v in original.items() if k!='sha256'})):
                raise ValueError('Original attempt changed')
            path=target/name/'attempts'/(digest(identity)+'.json')
            needs=bool(original['judgment'].get('error') or original['candidate_judgment'].get('error'))
            if path.exists():
                record=json.loads(path.read_text())
                if record['sha256']!=digest(normalized_json({k:v for k,v in record.items() if k!='sha256'})):
                    raise ValueError('Follow-up attempt changed')
                if needs and record.get('followup_original_sha256')!=original['sha256']:raise ValueError('Original pin changed')
                if not needs and record!=original:raise ValueError('Nonfailed judgment changed')
            else:
                record=followup(q,original,model,panel['registry'],original_report['system_type']) if needs else original
                immutable_json(path,record)
            if record['output']!=original['output']:raise ValueError('Follow-up changed generated answer')
            if needs:
                changed.append({'system':name,'id':identity,'original_sha256':original['sha256'],'followup_sha256':record['sha256']})
                print(json.dumps({'system':name,'case':identity,'judge_followup_saved':True,'new_provider_attempts':model.provider_attempts}),flush=True)
            records.append(record)
        adapter=SimpleNamespace(config=original_report['config'],system_type=original_report['system_type'])
        report=summarize(records,cases,adapter,{**original_report['manifests'],'judgment_followup_original_report':original_report['logical_sha256']})
        report_path=target/name/'report.json'
        if report_path.exists():
            if json.loads(report_path.read_text())!=report:raise ValueError('Immutable follow-up report changed')
        else:immutable_json(report_path,report)
        reports[name]=report;records_by_system[name]=records;cases_by_panel[panel_name]=cases
    required_review=render_followup_review(target,batch,reports,records_by_system,cases_by_panel,changed if args.review_new_only else None)
    template={**manifest,'calibration_batch':str(target.relative_to(ROOT)),'status':'pending owner review','reviewer':None,'reviewed_at':None,'approval_text':None,
              'review_pack_sha256':digest((target/'owner-review.md').read_text()),'required_review_case_ids':required_review,
              'report_sha256':{str((target/name/'report.json').relative_to(ROOT)):r['logical_sha256'] for name,r in reports.items()}}
    (target/'review-template.json').write_text(json.dumps(template,indent=2)+'\n')
    result={'kind':manifest['kind'],'batch':str(target.relative_to(ROOT)),'original_batch':str(batch.relative_to(ROOT)),
            'configuration_sha256':freeze['configuration_sha256'],'systems':reports,'changed_judgment_cases':changed,
            'this_execution_model_attempts':model.provider_attempts,'this_execution_embedding_attempts':0,'answers_unchanged':True,'human_review_completed':False,
            'required_review_case_ids':required_review}
    (target/'execution-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'followup_batch':result['batch'],'new_model_attempts':model.provider_attempts,'changed_judgment_cases':len(changed)}),flush=True)


if __name__=='__main__':main()
