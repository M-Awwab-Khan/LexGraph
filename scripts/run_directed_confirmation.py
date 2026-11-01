#!/usr/bin/env python3
"""Fresh four-system confirmation, sequential requests and immutable old stores."""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.retrieval_v2.confirmation import inputs,DATABASE
from eval.expanded.experiment import ExpandedPgIndex,check_corpus,retrieve as v1,ranking_parity,summarize
from eval.graph.evaluate import database_fingerprint
from eval.harness.core import evidence_registry,validate_gold
from eval.retrieval.metrics import score
from src.baseline.index import make_index,reference_search
from src.baseline.provider import sanitized_failure
from src.ingest.load import psql
from src.ingest.review import digest,normalized_json
from src.ingest.sources import SourceCatalog
from src.retrieval.cache import CachedEmbeddings
from src.retrieval_v2 import Config,retrieve


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cache-only',action='store_true');parser.add_argument('--pause-seconds',type=float,default=3);args=parser.parse_args()
    if args.pause_seconds<0:raise ValueError('Invalid request pacing')
    gates=[json.loads((ROOT/name).read_text()) for name in ('docs/directed-retrieval-implementation.json','docs/directed-confirmation-implementation.json')]
    for gate in gates:
        for name,sha in gate['source_sha256'].items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Frozen confirmation implementation changed: '+name)
    fresh,gold,review_index,ledger,bundle,snapshot,corpus=inputs()
    catalog=SourceCatalog(ROOT);catalog.require(fresh['primary_source']['sha256'],fresh['primary_source']['requested_url'])
    registry=evidence_registry(bundle)
    for q in gold:validate_gold(q,registry,{q['id']:{'case_sha256':digest(normalized_json(q)),'reviewer':ledger['reviewer'],'reviewed_at':ledger['reviewed_at'],'judgment_approved':True}})
    before={db:database_fingerprint(database=db) for db in ('lexgraph_pk_v2','lexgraph_pk_expanded_v1')}
    folder=ROOT/'data/processed/evaluation/directed-fresh';(folder/'approved-combined-bundle.json').write_text(json.dumps(bundle,indent=2)+'\n')
    index_path=folder/'index.json';document_calls=0
    if index_path.exists():index=json.loads(index_path.read_text())
    else:
        if args.cache_only:raise ValueError('Fresh combined index absent; model calls disabled')
        cache_dir=folder/'document-vectors';cache_dir.mkdir(exist_ok=True)
        # Read-through copies preserve the existing vector cache and avoid billing
        # previously embedded documents again. Content/config hashes are checked.
        for path in (ROOT/'data/processed/evaluation/expanded/document-vectors').glob('*.json'):
            dest=cache_dir/path.name
            if not dest.exists():shutil.copy2(path,dest)
        from eval.expanded.provider import SequentialDocuments
        embedder=SequentialDocuments(cache_dir,args.pause_seconds)
        index=make_index(corpus,embedder);document_calls=embedder.calls
        index_path.write_text(json.dumps(index)+'\n')
    check_corpus(index,corpus)
    if psql(f"SELECT count(*) FROM pg_database WHERE datname='{DATABASE}'",database='postgres')=='0':psql('CREATE DATABASE '+DATABASE,database='postgres')
    psql('CREATE EXTENSION IF NOT EXISTS vector',database=DATABASE)
    store=ExpandedPgIndex(index,database=DATABASE);store.load();new_before=database_fingerprint(database=DATABASE)
    if args.cache_only:
        class Disabled:
            config=index['manifest']['embedding_config']
            def query(self,text):raise ValueError('Fresh query vector missing; live calls disabled')
        provider=Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider=QueryEmbeddings();provider.config={**provider.config,'document_http_attempts':1}
    for name in ('provider','model','query_task','auto_truncate'):
        if provider.config[name]!=index['manifest']['embedding_config'][name]:raise ValueError('Fresh query/document configuration changed')
    cache=CachedEmbeddings(provider,folder/'query-vectors',index['manifest']['dimension'])
    batch=ROOT/'results/runs'/('directed-fresh-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);batch.mkdir(parents=True)
    chosen=gates[0]['selected'];budgets=(4,8,16)
    names=[f'{s}{b}' for s in ('directed','routed_flat','plain_flat','v1_graph') for b in budgets]
    manifest={'kind':'Fresh independent article-family retrieval confirmation; not generated-answer accuracy',
              'fresh_gold_sha256':ledger['gold_sha256'],'corpus_sha256':corpus['corpus_sha256'],'approval_sha256':digest(normalized_json(ledger)),
              'index_manifest':index['manifest'],'snapshot_sha256':snapshot.sha256,'selected_config':chosen,
              'budgets':list(budgets),'primary_budget':16,'implementation_gates':gates,
              'package_versions':{p:importlib.metadata.version(p) for p in ('google-genai','google-auth','requests','python-dotenv')},
              'request_concurrency':1,'pause_seconds':args.pause_seconds}
    (batch/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    records=[];all_scores={name:[] for name in names}
    for q in gold:
        outputs={};audit=None;error=None;parity=True
        try:
            if not any(v['covered_from']<=q['as_of']<v['covered_until'] for v in bundle['versions']):
                outputs={name:{'status':'unknown','evidence_ids':[]} for name in names}
            else:
                if cache.provider_attempts and not args.cache_only:time.sleep(args.pause_seconds)
                vector=cache.query(q['question']);ranked=store.search(vector,q['as_of'],len(index['chunks']))
                reference=reference_search(index,vector,q['as_of'],len(index['chunks']));audit=ranking_parity(ranked,reference)
                parity=audit['passed']
                if not parity:raise ValueError('Selected-prefix/cosine reference validation failed')
                for budget in budgets:
                    config=Config(evidence_budget=budget,reference_first=chosen['reference_first'],entry_k=chosen['entry_k'],max_hops=chosen['max_hops'],node_limit=chosen['node_limit'])
                    directed=retrieve(snapshot,ranked,q['question'],q['as_of'],config=config)
                    routed=retrieve(snapshot,ranked,q['question'],q['as_of'],config=config,graph=False)
                    old,flat=v1(snapshot,ranked,q['as_of'],budget)
                    check_directed=retrieve(snapshot,reference,q['question'],q['as_of'],config=config)
                    check_routed=retrieve(snapshot,reference,q['question'],q['as_of'],config=config,graph=False)
                    check_old,_=v1(snapshot,reference,q['as_of'],budget)
                    parity=parity and directed['evidence_ids']==check_directed['evidence_ids'] and routed['evidence_ids']==check_routed['evidence_ids'] and old['evidence_ids']==check_old['evidence_ids']
                    if not parity:raise ValueError('Selected evidence reference validation failed')
                    outputs.update({f'directed{budget}':directed,f'routed_flat{budget}':routed,f'plain_flat{budget}':flat,f'v1_graph{budget}':old})
        except Exception as exc:
            error=sanitized_failure(exc);outputs={name:{'status':'error','evidence_ids':[]} for name in names}
        scores={name:score(q,out,registry,graph=name.startswith(('directed','v1_graph'))) for name,out in outputs.items()}
        for name,sc in scores.items():all_scores[name].append(sc)
        record={'id':q['id'],'split':'test','type':q['primary_type'],'parity':parity,'rank_audit':audit,'error':error,
                'outputs':{name:{'status':out['status'],'evidence_ids':out['evidence_ids'],'core_sha256':out.get('logical_sha256')} for name,out in outputs.items()},'scores':scores}
        records.append(record)
        (batch/(q['id'].replace('/','-')+'.json')).write_text(json.dumps({'question':q['question'],'record':record,'directed16':outputs['directed16']},indent=2)+'\n')
        (batch/'checkpoint.json').write_text(json.dumps(records,indent=2)+'\n')
        print(json.dumps({'id':q['id'],'status':outputs['directed16']['status'],'provider_attempts':cache.provider_attempts,'error':error}),flush=True)
    systems={name:summarize(rows,gold) for name,rows in all_scores.items()}
    after={db:database_fingerprint(database=db) for db in before};new_after=database_fingerprint(database=DATABASE)
    logical={'manifest':manifest,'cases':records,'systems':systems}
    report={**logical,'logical_sha256':digest(normalized_json(logical)),'recorded_at':datetime.now(timezone.utc).isoformat(),
            'run_directory':str(batch.relative_to(ROOT)),'document_provider_calls':document_calls,'query_provider_attempts':cache.provider_attempts,
            'generation_calls':0,'judge_calls':0,'billed_cost':None,'old_databases_unchanged':before==after,
            'fresh_database_unchanged_during_queries':new_before==new_after,'old_fingerprints_before':before,'old_fingerprints_after':after,
            'fresh_fingerprints_before':new_before,'fresh_fingerprints_after':new_after,
            'limitations':['Named exact-quote and unnamed exact-phrase retrieval tasks, not semantic answer quality',
                           'Article-family and shared-evidence dependencies; macro scores descriptive',
                           'Routed flat isolates direct name lookup from graph-specific benefit',
                           'One independently reviewed edition point; five unsupported variants share one policy',
                           'No setting changes following fresh held-out outcomes; failures included; one HTTP attempt']}
    (batch/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'results'/('directed-fresh-replay.json' if args.cache_only else 'directed-fresh.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'run_directory':report['run_directory'],'logical_sha256':report['logical_sha256'],'old_unchanged':before==after,'query_attempts':cache.provider_attempts,'failures':systems['directed16']['all']['failures'],'primary_test':{name:systems[name]['splits']['test'] for name in ('directed16','routed_flat16','plain_flat16','v1_graph16')}}),flush=True)
    return 0 if before==after and new_before==new_after and all(r['parity'] for r in records) else 1


if __name__=='__main__':raise SystemExit(main())
