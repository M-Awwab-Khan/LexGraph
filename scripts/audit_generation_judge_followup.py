#!/usr/bin/env python3
"""Verify conditional judge scores and report a post-hoc shared-success diagnostic."""
import json
import argparse
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.generation.inputs import panel_inputs
from eval.generation.experiment import candidate_output,summarize
from eval.harness.core import score,aggregate
from eval.harness.judge import validate_decision,prompt
from src.ingest.review import digest,normalized_json


def shared_success_ids(records):
    sets=[{r['id'] for r in rows if r['output']['status']=='ok' and r['judgment']['decision'] is not None} for rows in records.values()]
    return sorted(set.intersection(*sets)) if sets else []


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--summary',type=Path,default=ROOT/'results/generation-test-judge-followup.json')
    parser.add_argument('--output',type=Path,default=ROOT/'results/generation-judge-followup-audit.json');args=parser.parse_args()
    if not args.summary.resolve().is_relative_to((ROOT/'results').resolve()) or not args.output.resolve().is_relative_to((ROOT/'results').resolve()):raise ValueError('Local results paths required')
    summary=json.loads(args.summary.read_text())
    batch=ROOT/summary['batch'];base=ROOT/summary['original_batch'];panels={};by_panel={};verified=0;changed=0
    for name,report in summary['systems'].items():
        panel_name=name.split('/')[0]
        if panel_name not in panels:panels[panel_name]=panel_inputs(panel_name)
        panel=panels[panel_name];questions={q['id']:q for q in panel['gold']};rows=[];cases=[]
        for identity in report['case_ids']:
            relative=Path(name)/'attempts'/(digest(identity)+'.json')
            original=json.loads((base/relative).read_text());record=json.loads((batch/relative).read_text());q=questions[identity]
            for item in (original,record):
                if item['sha256']!=digest(normalized_json({k:v for k,v in item.items() if k!='sha256'})):raise ValueError('Attempt checksum mismatch')
            if record['output']!=original['output']:raise ValueError('Generated answer changed')
            if record!=original:
                changed+=1
                if record.get('followup_original_sha256')!=original['sha256']:raise ValueError('Original pin changed')
            for field,output in [('judgment',record['output']),('candidate_judgment',candidate_output(record['output']))]:
                old=original[field];current=record[field]
                if not old.get('error') and current!=old:raise ValueError('Successful original judgment replaced')
                if old.get('error') and current.get('decision') is not None:
                    judged_output=record['output'] if current.get('reused_released_judgment') else output
                    if current['prompt']!=prompt(q,judged_output,panel['registry']):raise ValueError('Judge prompt changed')
                    if validate_decision(json.loads(current['raw']['text']),output,q)!=current['decision']:raise ValueError('Saved judge differs from actual response')
                key='score' if field=='judgment' else 'candidate_score'
                if score(q,output,panel['registry'],report['system_type'],current['decision'])!=record[key]:raise ValueError('Score recomputation differs')
            rows.append(record);cases.append(q);verified+=1
        adapter=SimpleNamespace(config=report['config'],system_type=report['system_type'])
        if summarize(rows,cases,adapter,report['manifests'])!=report:raise ValueError('Conditional report recomputation differs')
        by_panel.setdefault(panel_name,{})[name]=rows
    diagnostic={}
    for panel_name,systems in by_panel.items():
        selected=shared_success_ids(systems)
        diagnostic[panel_name]={'kind':'Post-hoc diagnostic, conditional on every compared system succeeding and having a released-answer judgment; not the primary benchmark',
            'included_case_ids':selected,'included_cases':len(selected),
            'excluded_case_ids':sorted({r['id'] for rows in systems.values() for r in rows}-set(selected)),
            'systems':{name:aggregate([r['score'] for r in rows if r['id'] in selected]) for name,rows in systems.items()}}
    result={'kind':'Offline audit of separate judge follow-up; original scores and all generated answers preserved',
        'batch':summary['batch'],'verified_unchanged_answers':verified,'changed_judgment_cases':changed,
        'all_conditional_scores_and_reports_recomputed':True,'model_calls':0,'embedding_calls':0,
        'conditional_summary_sha256':digest(args.summary.read_text()),
        'shared_success_diagnostic':diagnostic,'human_review_completed':False}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'verified_unchanged_answers':verified,'changed_judgment_cases':changed,
        'shared_success':{p:{'cases':v['included_cases'],'accuracy':{n:r['accuracy'] for n,r in v['systems'].items()}} for p,v in diagnostic.items()},'new_model_calls':0}))


if __name__=='__main__':main()
