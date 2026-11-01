#!/usr/bin/env python3
"""Correct held-out review labels and audit disagreements/unknown usage, no calls."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.ingest.review import digest,normalized_json
from src.generation.cache import immutable_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--batch',required=True,type=Path)
    parser.add_argument('--output',type=Path);args=parser.parse_args()
    target=(args.output or ROOT/'results/generation-heldout-review-audit.json').resolve()
    if not target.is_relative_to((ROOT/'results').resolve()) or target.exists():raise ValueError('Use a new audit path under results/')
    batch=args.batch.resolve()
    if not batch.is_relative_to((ROOT/'results/runs').resolve()):raise ValueError('Local run batch required')
    manifest=json.loads((batch/'batch.json').read_text())
    if manifest['split']!='test':raise ValueError('Do not alter approved development review packs')
    approval_path=ROOT/'docs/reviews/generation-heldout-owner.json'
    if approval_path.exists():
        approval=json.loads(approval_path.read_text())
        if approval.get('reviewed_batch')==str(batch.relative_to(ROOT)):
            raise ValueError('Preserve already reviewed held-out pack')
    summary=json.loads((batch/'execution-summary.json').read_text())
    disagreements=[];errors=[];usage={'kind':'Reported response token usage; actual charged totals unknown',
                                   'logical_successful_response_tokens':{'generation_input':0,'generation_output':0,'support_input':0,'support_output':0},
                                   'unknown_failed_generation_usage':0,'unknown_failed_support_usage':0,
                                   'note':'Successful cached responses may repeat across logical outputs. Failed RPC token usage is unknown; zero initialization placeholders must not be read as measured usage. Billed cost is unknown.'}
    for name in summary['systems']:
        report=json.loads((batch/name/'report.json').read_text())
        if report['logical_sha256']!=digest(normalized_json({k:v for k,v in report.items() if k!='logical_sha256'})):
            raise ValueError('Frozen report changed')
        for path in sorted((batch/name/'attempts').glob('*.json')):
            record=json.loads(path.read_text());output=record['output']
            if record['sha256']!=digest(normalized_json({k:v for k,v in record.items() if k!='sha256'})):
                raise ValueError('Immutable attempt changed')
            audit=output.get('support_audit') or {}
            candidate_decisions={d['claim_index']:d for d in (record['candidate_judgment'].get('decision') or {}).get('claim_support',[])}
            for check in audit.get('checks',[]):
                other=candidate_decisions.get(check['claim_index'])
                if check['integrity_passed'] and not audit.get('error') and other and check['supported']!=other['supported']:
                    disagreements.append({'system':name,'id':record['id'],'claim_index':check['claim_index'],
                                          'verifier_supported':check['supported'],'candidate_judge_supported':other['supported']})
            if output['status']!='ok' or record['judgment'].get('error') or record['candidate_judgment'].get('error'):
                errors.append({'system':name,'id':record['id'],'stage':output['verification_status'],
                               'output_error':output.get('error'),'judge_error':record['judgment'].get('error'),
                               'candidate_judge_error':record['candidate_judgment'].get('error')})
            for stage,raw,calls in [('generation',output.get('raw_generation'),output['generation_model_calls']),
                                    ('support',audit.get('raw_support'),output['support_model_calls'])]:
                if calls and not raw:usage['unknown_failed_'+stage+'_usage']+=1
                if raw:
                    metadata=raw.get('usage') or {}
                    for direction in ('input','output'):
                        key=stage+'_'+direction
                        count=metadata.get(direction+'_tokens')
                        if isinstance(count,int):usage['logical_successful_response_tokens'][key]+=count
    pack=batch/'owner-review.md';original=pack.read_text()
    if '# Spec 006 development calibration review' not in original:raise ValueError('Review already prepared or unexpected format')
    immutable_json(batch/'review-render-original.json',{'text':original,'sha256':digest(original)})
    revised=original.replace('# Spec 006 development calibration review','# Spec 006 held-out judgment review',1)
    revised=revised.replace('These are development cases, not held-out results.','These are the frozen historical43 and fresh149 held-out answer comparisons.',1)
    if manifest.get('kind','').startswith('Conditional'):
        revised=revised.replace('# Spec 006 held-out judgment review','# Spec 006 held-out judgment review — conditional judge follow-up',1)
        revised+='\nThis pack includes separate failed-judge follow-ups. Generated answers, support decisions and original pipeline failures are unchanged. Original first-pass reports remain preserved. Review scope follows the required case IDs in review-template.json; previous owner approvals remain recorded separately.\n'
    appendix=['\n## Verification and gold-judge disagreements\n',
              'These automated disagreements are not established errors. Review actual claims/cited text before deciding. No decisions or scores were changed.']
    appendix += ['- '+d['system']+' / '+d['id']+' / claim '+str(d['claim_index'])+': verifier '+str(d['verifier_supported'])+', candidate gold judge '+str(d['candidate_judge_supported']) for d in disagreements]
    appendix += ['\n## Provider/schema/judgment failures\n']+[ '- '+json.dumps(e) for e in errors]
    appendix += ['\n## Token usage limitation\n',usage['note']]
    pack.write_text(revised+'\n'.join(appendix)+'\n')
    template=batch/'review-template.json';gate=json.loads(template.read_text())
    gate['review_pack_sha256']=digest(pack.read_text());gate['heldout_disagreements']=disagreements
    template.write_text(json.dumps(gate,indent=2)+'\n')
    result={'kind':'Held-out review preparation; metadata only; no model calls or score changes',
            'batch':str(batch.relative_to(ROOT)),'review_pack_sha256':gate['review_pack_sha256'],
            'disagreements':disagreements,'errors':errors,'usage_audit':usage,'human_review_completed':False}
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'review_pack':str(pack.relative_to(ROOT)),'disagreements':len(disagreements),'error_cases':len(errors),'new_model_calls':0}))


if __name__=='__main__':main()
