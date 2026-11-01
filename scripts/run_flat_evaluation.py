#!/usr/bin/env python3
"""Immutable dev/test baseline runs; held-out runs require pinned human calibration."""
import argparse,json,sys,importlib.metadata,uuid
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.harness.runner import run
from eval.harness.core import evidence_registry,validate_gold
from eval.harness.judge import prompt,validate_decision,VERSION as JUDGE_VERSION,INSTRUCTIONS as JUDGE_INSTRUCTIONS
from src.ingest.review import digest,normalized_json
from src.baseline.adapters import FlatAdapter,NoRetrievalAdapter,VERSION,INSTRUCTIONS,CONTROL_INSTRUCTIONS
from src.baseline.index import PgVectorIndex,validate_index
from src.baseline.provider import chat_model,VertexEmbeddings,sanitized_failure

class LiveJudge:
    def __init__(self,model):self.model=model
    def __call__(self,q,answer,registry):
        request=prompt(q,answer,registry)
        raw=self.model.invoke(request['instructions'],request['data'])
        audit={'raw':raw,'prompt':request,'decision':{}}
        try:
            audit['decision']=validate_decision(json.loads(raw['text']),answer,q)
            if len(audit['decision'].get('claim_support',[]))!=len(answer.get('claims',[])):raise ValueError('Every answer claim requires a support decision')
        except Exception as exc:audit['invalid_decision']=type(exc).__name__;audit['decision']={}
        return audit

def inputs():
    bundle=json.loads((ROOT/'data/processed/ingest/bundle.json').read_text())
    cases=json.loads((ROOT/'data/processed/evaluation/originals.json').read_text())
    split=json.loads((ROOT/'data/processed/evaluation/split.json').read_text())
    approvals=json.loads((ROOT/'docs/reviews/gold-owner-2026-10-11.json').read_text())
    review=json.loads((ROOT/'eval/questions/review-index.json').read_text())
    if digest(normalized_json(cases))!=review['originals_sha256'] or digest(normalized_json(split))!=review['split_sha256'] or bundle['bundle_sha256']!=review['graph_bundle_sha256']:raise ValueError('Frozen evaluation input changed')
    registry=evidence_registry(bundle)
    for case in cases:validate_gold(case,registry,approvals['approvals'])
    return bundle,cases,split,registry,approvals

def review_pack(path,report,cases):
    by_id={q['id']:q for q in cases};lines=['# Dev judge calibration review','',f'Run hash: {report["logical_sha256"]}',f'System: {report["system_type"]}','', 'Review model answers, judge scores and citation-support decisions. Gold approval does not approve these outputs.','']
    for row in report['outputs']:
        q=by_id[row['id']];lines += [f'## {q["id"]}',f'Question: {q["question"]}',f'As of: {q["as_of"]}',f'Gold: {q["gold_answer"]}',f'Model answer: {row["output"].get("answer", "")}',f'Status: {row["output"]["status"]}',f'Judge: {json.dumps(row["judgment"],ensure_ascii=False)}',f'Citation flags: {json.dumps(row["output"].get("verifier_flags",[]))}', 'Claims: '+json.dumps(row['output'].get('claims',[]),ensure_ascii=False),'Retrieved passages:']
        for c in row['output'].get('supplied_context',[]):lines += [f'- {c["id"]}: {c["text"]}']
        lines += ['']
    (path/'human-review.md').write_text('\n'.join(lines)+'\n')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--split',choices=('dev','test'),default='dev');parser.add_argument('--system',choices=('flat_rag','no_retrieval','both'),default='both');args=parser.parse_args()
    try:
        bundle,all_cases,split,registry,approval=inputs()
        index_metadata=json.loads((ROOT/'docs/flat-index-manifest.json').read_text())
        index=json.loads((ROOT/index_metadata['cache_directory']/'index.json').read_text());validate_index(index)
        from src.baseline.corpus import accepted_corpus
        corpus=accepted_corpus(ROOT)
        if index['manifest']['index_id']!=index_metadata['index_id'] or index['manifest']['corpus_sha256']!=corpus['corpus_sha256'] or index['chunks']!=corpus['chunks']:raise ValueError('Frozen baseline index/corpus changed')
        model=chat_model();judge=LiveJudge(chat_model());embeddings=VertexEmbeddings()
        versions={d.metadata['Name']:d.version for d in importlib.metadata.distributions()}
        static={'provider_budget_approved':True,'graph_sha256':bundle['bundle_sha256'],'corpus_sha256':index['manifest']['corpus_sha256'],'dataset_sha256':approval['approved_pack_sha256'],'split_sha256':digest(normalized_json(split)),'generation_prompt':{'flat':INSTRUCTIONS,'control':CONTROL_INSTRUCTIONS,'version':VERSION},'judge_prompt':{'version':JUDGE_VERSION,'instructions':JUDGE_INSTRUCTIONS},'generation_model':model.config,'judge_model':judge.model.config,'package_versions':versions,'seed':split['seed'],'index_id':index['manifest']['index_id'],'split_name':args.split,'benchmark_exclusions':619,'human_calibration':'pending' if args.split=='dev' else 'approved'}
        static['configuration_sha256']=digest(normalized_json(static))
        if args.split=='test':
            gate=json.loads((ROOT/'docs/reviews/baseline-calibration-owner.json').read_text())
            expected={k:static[k] for k in ('index_id','generation_model','judge_model','judge_prompt','split_sha256')}
            if gate.get('configuration_sha256')!=digest(normalized_json(expected)) or not gate.get('reviewer') or not gate.get('reviewed_at'):raise ValueError('Human dev calibration required for this configuration')
        cases=[q for q in all_cases if split['assignments'][q['id']]==args.split]
        batch=ROOT/'results/runs'/('baseline-'+args.split+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);batch.mkdir(parents=True,exist_ok=False)
        systems=('flat_rag','no_retrieval') if args.system=='both' else (args.system,)
        for system in systems:
            store=PgVectorIndex(index);store.check()
            adapter=FlatAdapter(store,embeddings,model,registry) if system=='flat_rag' else NoRetrievalAdapter(model)
            report=run(cases,adapter,registry,approval['approvals'],manifests=static,judge=judge,output_root=batch/system)
            path=next((batch/system).iterdir());review_pack(path,report,cases)
            summary={'split':args.split,'system':system,'attempted':report['aggregate']['attempted'],'failures':report['aggregate']['failures'],'aggregate':report['aggregate'],'strata':report['strata'],'logical_sha256':report['logical_sha256'],'report_directory':str(path.relative_to(ROOT)),'human_review_completed':False,'costs':report['costs'],'judge_costs':report['judge_costs']}
            (batch/(system+'-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
            print(json.dumps({'system':system,'split':args.split,'attempted':summary['attempted'],'failures':summary['failures'],'report_directory':summary['report_directory']}),flush=True)
        template={'configuration_sha256':digest(normalized_json({k:static[k] for k in ('index_id','generation_model','judge_model','judge_prompt','split_sha256')})),'dev_batch':str(batch.relative_to(ROOT)),'reviewer':None,'reviewed_at':None,'status':'pending owner review; never self-approved'}
        (batch/'calibration-template.json').write_text(json.dumps(template,indent=2)+'\n')
        print(json.dumps({'batch':str(batch.relative_to(ROOT)),'human_review':'pending'}),flush=True)
    except Exception as exc:
        print(json.dumps({'failure':sanitized_failure(exc)}),flush=True);sys.exit(1)
if __name__=='__main__':main()
