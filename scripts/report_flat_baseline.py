#!/usr/bin/env python3
"""Summarize immutable live runs; prepare the actual required human review."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.ingest.review import normalized_json,digest
from eval.harness.core import score,aggregate
from eval.harness.judge import validate_decision

def complete_reports(split_name,system):
    candidates=[]
    for batch in (ROOT/'results/runs').glob('baseline-'+split_name+'-*'):
        for p in (batch/system).glob('*/report.json'):
            r=json.loads(p.read_text())
            if r['system_type']==system and r['manifests']['split_name']==split_name:candidates.append((p,r))
    if not candidates:raise ValueError('No completed '+split_name+' '+system+' report')
    return sorted(candidates,key=lambda x:str(x[0]))[-1]

def main():
    questions=json.loads((ROOT/'data/processed/evaluation/originals.json').read_text());by_id={q['id']:q for q in questions}
    reports={system:complete_reports('test',system) for system in ('flat_rag','no_retrieval')}
    for system,(path,report) in reports.items():
        if report['aggregate']['attempted']!=43:raise ValueError('Incomplete held-out item count')
        if len({r['id'] for r in report['outputs']})!=43:raise ValueError('Held-out IDs missing/duplicated')
    key=digest(normalized_json({'runs':{s:r['logical_sha256'] for s,(_,r) in reports.items()},'review_version':'human-v2'}))
    folder=ROOT/'data/processed/baseline'/('heldout-review-'+key);folder.mkdir(parents=True,exist_ok=True)
    required={s:sorted(set(r['human_review_required'])|{row['id'] for row in r['outputs'] if row['judgment_error']}) for s,(_,r) in reports.items()}
    proposed={}
    for system,(_,report) in reports.items():
        proposed[system]={}
        for row in report['outputs']:
            if not row['judgment_error']:continue
            try:
                decision=json.loads(row['judge_audit']['raw']['text'])
                # Schema-only proposals: no score is changed until human review.
                for key in ('uncertain','disputed'):
                    if decision.get(key) is None:decision[key]=False
                if not row['output'].get('claims'):decision['claim_support']=[]
                validate_decision(decision,row['output'],by_id[row['id']])
                proposed[system][row['id']]=decision
            except Exception:proposed[system][row['id']]=None
    union=sorted(set().union(*[set(ids) for ids in required.values()]))
    lines=['# Held-out baseline/control human review','', 'These are the frozen test outputs. Review the required cases and judge decisions; do not tune questions or retrieval from them.','', 'Required IDs per system: '+json.dumps(required),'']
    for identity in union:
        q=by_id[identity];lines += ['## '+identity,'Question: '+q['question'],'As of: '+q['as_of'],'Gold: '+q['gold_answer'],'']
        for system,(path,report) in reports.items():
            if identity not in required[system]:continue
            row=next(x for x in report['outputs'] if x['id']==identity)
            lines += ['### '+system,'Run hash: '+report['logical_sha256'],'Model: '+row['output'].get('answer',''),'Status: '+row['output']['status'],'Claims: '+json.dumps(row['output'].get('claims',[]),ensure_ascii=False),'Judge: '+json.dumps(row['judgment'],ensure_ascii=False),'Citation flags: '+json.dumps(row['output'].get('verifier_flags',[])), '']
            for c in row['output'].get('supplied_context',[]):
                if any(c['id'] in claim.get('citations',[]) for claim in row['output'].get('claims',[])):lines += ['Cited passage '+c['id']+': '+c['text'],'']
            if row['judgment_error']:lines += ['Judge validation error: '+row['judgment_error'],'Raw malformed judge: '+str((row.get('judge_audit') or {}).get('raw',{}).get('text')),'Proposed schema-only correction (normalize null flags; remove support entries for nonexistent claims), awaiting human approval: '+json.dumps(proposed[system][identity],ensure_ascii=False),'']
    pack='\n'.join(lines)+'\n';dest=folder/'owner-review.md'
    if dest.exists() and dest.read_text()!=pack:raise ValueError('Review pack changed')
    if not dest.exists():dest.write_text(pack)
    template={'review_pack_sha256':digest(pack),'review_pack':str(dest.relative_to(ROOT)),'required_ids':required,'run_hashes':{s:r['logical_sha256'] for s,(_,r) in reports.items()},'reviewer':None,'reviewed_at':None,'reviews':{},'proposed_judge_resolutions':proposed,'status':'pending actual human review'}
    (folder/'review-template.json').write_text(json.dumps(template,indent=2)+'\n')
    ledger_path=ROOT/'docs/reviews/baseline-heldout-owner.json';ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else None
    human_complete=False
    if ledger:
        if ledger.get('review_pack_sha256')!=template['review_pack_sha256'] or ledger.get('run_hashes')!=template['run_hashes']:raise ValueError('Review ledger does not match runs')
        human_complete=bool(ledger.get('reviewer') and ledger.get('reviewed_at') and all(set(ledger.get('reviews',{}).get(s,{}))>=set(ids) for s,ids in required.items()))
    systems={}
    for system,(path,report) in reports.items():
        effective_scores=[];registry=json.loads((path.parent/'evidence.json').read_text())
        for row in report['outputs']:
            decision=row['judgment']
            if human_complete and row['id'] in ledger['reviews'].get(system,{}):
                record=ledger['reviews'][system][row['id']]
                decision=record.get('approved_judgment',decision)
                if decision is not None:validate_decision(decision,row['output'],by_id[row['id']])
            effective_scores.append(score(by_id[row['id']],row['output'],registry,system,decision))
        effective_aggregate=aggregate(effective_scores)
        effective_strata={kind:aggregate([sc for sc in effective_scores if sc['stratum']==kind]) for kind in {sc['stratum'] for sc in effective_scores}}
        known_usage={name:sum((row['output'].get('usage') or {}).get(name,0) or 0 for row in report['outputs']) for name in ('input_tokens','output_tokens')}
        known_usage['items_with_unknown_usage']=sum(not row['output'].get('usage') for row in report['outputs'])
        systems[system]={'known_generation_usage':known_usage,'model_judge_aggregate':report['aggregate'],'effective_scores':effective_scores,'attempted':report['aggregate']['attempted'],'failures':report['aggregate']['failures'],'aggregate':effective_aggregate,'strata':effective_strata,'logical_sha256':report['logical_sha256'],'report_directory':str(path.parent.relative_to(ROOT)),'generation_usage':report['costs'],'judge_usage':report['judge_costs'],'human_review_required':required[system],'effective_human_review_completed':human_complete,'implementation':'d58dbdc; docs/baseline-implementation.json'}
    summary={'kind':'real held-out baseline/control; bounded approved originals','recorded_at':datetime.now(timezone.utc).isoformat(),'split':'43 held-out originals; 7 dev excluded','benchmark_quarantined':619,'graph_system_implemented':False,'systems':systems,'human_review_complete':human_complete,'review_pack':str(dest.relative_to(ROOT)),'review_pack_sha256':template['review_pack_sha256'],'limitations':['Bounded 37-unit corpus often fits entirely within date-filtered budget 16','Dev calibration lacks multi-hop/Schedule examples','No LEGAL-UQA scoring or graph comparison','Monetary billing charges unknown; token/call metadata retained'],'frozen_manifests':{s:r['manifests'] for s,(_,r) in reports.items()}}
    # Model package names/settings are non-secret; source passages/output text stay local.
    (ROOT/'results/flat-baseline-heldout.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'human_review_complete':human_complete,'required_counts':{s:len(ids) for s,ids in required.items()},'review_pack':str(dest.relative_to(ROOT)),'systems':{s:{'accuracy':r['aggregate']['accuracy'],'failures':r['failures']} for s,r in systems.items()}}))
if __name__=='__main__':main()
