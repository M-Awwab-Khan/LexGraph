#!/usr/bin/env python3
"""Sequential retrieval-only dev/test evaluation; frozen code, identical vectors."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_flat_evaluation import inputs
from src.graph import GraphSnapshot,PostgresGraphStore
from src.retrieval import GraphRetriever,RetrievalConfig
from src.retrieval.cache import CachedEmbeddings
from src.retrieval.index import ReferenceIndex
from src.baseline.index import PgVectorIndex
from src.ingest.review import digest,normalized_json
from eval.retrieval.metrics import score,aggregate
from eval.graph.evaluate import database_fingerprint


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cache-only',action='store_true');parser.add_argument('--pause-seconds',type=float,default=3);args=parser.parse_args()
    if args.pause_seconds<0:raise ValueError('Invalid pause')
    _,cases,split,registry,approval=inputs()
    contract=json.loads((ROOT/'eval/retrieval/cases.json').read_text())
    if contract['sha256']!=digest(normalized_json({k:v for k,v in contract.items() if k!='sha256'})):raise ValueError('Frozen retrieval contract changed')
    config=RetrievalConfig(**contract['config']);gate=json.loads((ROOT/'docs/retrieval-implementation.json').read_text())
    for path,sha in gate['source_sha256'].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=sha:raise ValueError('Frozen implementation changed')
    before=database_fingerprint();expected=GraphSnapshot.accepted();snapshot=PostgresGraphStore.snapshot(expected)
    metadata=json.loads((ROOT/'docs/flat-index-manifest.json').read_text());index=json.loads((ROOT/metadata['cache_directory']/'index.json').read_text())
    if index['manifest']['index_id']!=metadata['index_id']:raise ValueError('Accepted index changed')
    store=PgVectorIndex(index);store.check()
    if args.cache_only:
        class Disabled:
            config={**index['manifest']['embedding_config'],'query_http_attempts':1}
            def query(self,text):raise ValueError('No cached vector; live model calls disabled')
        provider=Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider=QueryEmbeddings()
    cache=CachedEmbeddings(provider,ROOT/'data/processed/retrieval/query-vectors',metadata['dimension'])
    live=GraphRetriever(snapshot,store,cache,config=config)
    reference=GraphRetriever(expected,ReferenceIndex(index),cache,config=config)
    batch=ROOT/'results/runs'/('retrieval-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);batch.mkdir(parents=True,exist_ok=False)
    source_manifest={'contract_sha256':contract['sha256'],'graph_sha256':snapshot.bundle_sha256,'graph_snapshot_sha256':snapshot.sha256,'index_id':metadata['index_id'],
                     'config':asdict(config),'gold_sha256':digest(normalized_json(cases)),'split_sha256':digest(normalized_json(split)),
                     'embedding_config':provider.config,'package_versions':{name:importlib.metadata.version(name) for name in ('google-genai','google-auth','requests','python-dotenv')},'generation_calls':0,'judge_calls':0,'implementation':gate,'concurrency':1,'pause_seconds':args.pause_seconds}
    (batch/'manifest.json').write_text(json.dumps(source_manifest,indent=2)+'\n')
    records=[]; all_scores={s:[] for s in ('graph16','flat16','seed_only')};parity=[]
    for position,case in enumerate(sorted(cases,key=lambda q:(split['assignments'][q['id']]!='dev',q['id']))):
        if position and not args.cache_only:time.sleep(args.pause_seconds)
        start=time.perf_counter();attempts=cache.provider_attempts
        output=live.retrieve(case['question'],case['as_of'])
        flat={'status':output['status'],'evidence_ids':[]};seed_only={'status':output['status'],'evidence_ids':[]}
        case_parity=None
        if output['status']=='ok':
            vector=list(cache.last_vector)
            ranked=live.entry.ranked(vector,case['as_of'])
            flat['evidence_ids']=list(dict.fromkeys(u for c in ranked[:16] for u in c['evidence_units']))
            seed_only['evidence_ids']=[s['version_id'] for s in output['seeds']]
            control=reference.retrieve_vector(case['question'],vector,as_of=case['as_of'])
            case_parity={'id':case['id'],'seed_ids_equal':[s['version_id'] for s in output['seeds']]==[s['version_id'] for s in control['seeds']],
                         'expanded_hash_equal':output['logical_sha256']==control['logical_sha256'],
                         'flat_rank_equal':[c['id'] for c in ranked]==[c['id'] for c in reference.entry.ranked(vector,case['as_of'])]}
            parity.append(case_parity)
        outputs={'graph16':output,'flat16':flat,'seed_only':seed_only}
        scores={s:score(case,r,registry,graph=s=='graph16') for s,r in outputs.items()}
        for system,sc in scores.items():all_scores[system].append(sc)
        logical={'id':case['id'],'split':split['assignments'][case['id']],'status':output['status'],
                 'graph_evidence_ids':output['evidence_ids'],'flat_evidence_ids':flat['evidence_ids'],'seed_ids':seed_only['evidence_ids'],
                 'expansion_hash':output.get('logical_sha256'),'scores':scores,'parity':case_parity,'error':output.get('error')}
        records.append(logical)
        audit={'question':case['question'],'graph_output':output,'logical':logical,'elapsed_seconds':time.perf_counter()-start,'provider_attempts':cache.provider_attempts-attempts}
        (batch/(case['id'].replace('/','-')+'.json')).write_text(json.dumps(audit,indent=2)+'\n')
        (batch/'checkpoint.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'id':case['id'],'split':logical['split'],'status':output['status'],'graph_units':len(output['evidence_ids']),'provider_attempts':audit['provider_attempts'],'error':output.get('error')}),flush=True)
    after=database_fingerprint()
    result={'kind':'retrieval-only gold-unit metrics; not generated-answer accuracy','manifests':source_manifest,'cases':records,
            'systems':{s:{'all':aggregate(rows),'splits':{name:aggregate([r for r in rows if split['assignments'][r['id']]==name]) for name in ('dev','test')},
                           'strata':{kind:aggregate([r for r in rows if r['stratum']==kind]) for kind in ('temporal','multi-hop','schedule-exemption')}} for s,rows in all_scores.items()},
            'live_reference_parity':all(all(p[k] for k in ('seed_ids_equal','expanded_hash_equal','flat_rank_equal')) for p in parity),'parity_cases':len(parity),
            'tables_unchanged':before==after,'table_fingerprints_before':before,'table_fingerprints_after':after,
            'provider_attempts':cache.provider_attempts,'query_cache_events':cache.events,'billed_cost':None,'generation_calls':0,'judge_calls':0,
            'recorded_at':datetime.now(timezone.utc).isoformat(),'run_directory':str(batch.relative_to(ROOT)),
            'limitations':['Small active corpus often fits flat16 budget','Seed-only comparison has fewer final evidence units; expansion diagnostic only','No graph-generated answers, semantic support judgments or LEGAL-UQA scoring','Year-only dates default with an ambiguity warning','All request failures included; no automatic application or HTTP retry']}
    # Same retrieval outcomes can be replayed independent of timing/cache usage.
    logical={'cases':records,'systems':result['systems'],'contract_sha256':contract['sha256'],'index_id':metadata['index_id'],'graph_snapshot_sha256':snapshot.sha256}
    result['logical_sha256']=digest(normalized_json(logical))
    (batch/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    dest=ROOT/'results'/('retrieval-replay.json' if args.cache_only else 'graph-retrieval.json');dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'run_directory':result['run_directory'],'provider_attempts':result['provider_attempts'],'logical_sha256':result['logical_sha256'],
                      'parity':result['live_reference_parity'],'tables_unchanged':result['tables_unchanged'],
                      'heldout':{s:v['splits']['test'] for s,v in result['systems'].items()}}),flush=True)
    return 0 if result['tables_unchanged'] and result['live_reference_parity'] else 1


if __name__=='__main__':sys.exit(main())
