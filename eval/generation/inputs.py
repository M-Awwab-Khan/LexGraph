"""Approved gold and point-in-time runtimes; legal review is never inferred."""
import json
from pathlib import Path
from src.graph import GraphSnapshot
from src.baseline.corpus import build_corpus
from src.baseline.index import validate_index
from src.retrieval.cache import CachedEmbeddings
from eval.expanded.experiment import ExpandedPgIndex, check_corpus, approved_inputs
from eval.retrieval_v2.confirmation import inputs as combined_inputs
from eval.harness.core import evidence_registry, validate_gold
from src.ingest.review import digest, normalized_json

ROOT=Path(__file__).resolve().parents[2]


def panel_inputs(panel,root=ROOT):
    if panel=='historical':
        # This existing loader enforces the original signed gold/index pins.
        from scripts.run_flat_evaluation import inputs
        bundle,gold,split,registry,ledger=inputs()
        snapshot=GraphSnapshot.from_bundle(bundle)
        meta=json.loads((root/'docs/flat-index-manifest.json').read_text())
        index=json.loads((root/meta['cache_directory']/'index.json').read_text())
        folder=root/'data/processed/retrieval'; database='lexgraph_pk_v2'
        assignments=split['assignments']; approvals=ledger['approvals']
        corpus=build_corpus(bundle)
    elif panel in ('expanded','fresh'):
        if panel=='expanded':
            _,gold,ledger,bundle,snapshot,corpus=approved_inputs(root)
            folder=root/'data/processed/evaluation/expanded'; database='lexgraph_pk_expanded_v1'
        else:
            _,gold,_,ledger,bundle,snapshot,corpus=combined_inputs(root)
            folder=root/'data/processed/evaluation/directed-fresh'; database='lexgraph_pk_directed_v2'
        index=json.loads((folder/'index.json').read_text())
        assignments={q['id']:q['split'] for q in gold}
        approvals={q['id']:{'case_sha256':digest(normalized_json(q)), 'reviewer':ledger['reviewer'],
                           'reviewed_at':ledger.get('reviewed_at',ledger['recorded_at']), 'judgment_approved':True,
                           'review_id':ledger['review_id']} for q in gold}
        registry=evidence_registry(bundle)
    else: raise ValueError('Unknown generation panel')
    from src.ingest.sources import SourceCatalog
    catalog=SourceCatalog(root)
    for row in bundle['versions']+bundle.get('relations',[]):
        if row.get('verified'):
            for source in row['sources']: catalog.require(source['snapshot_sha256'],source['url'])
    validate_index(index); check_corpus(index,corpus)
    for q in gold: validate_gold(q,registry,approvals)
    return {'panel':panel,'gold':gold,'assignments':assignments,'registry':registry,'approvals':approvals,
            'snapshot':snapshot,'bundle':bundle,'corpus':corpus,'index':index,'folder':folder,'database':database}


def calibration_cases(panel):
    cases=[q for q in panel['gold'] if panel['assignments'][q['id']]=='dev']
    if panel['panel']=='historical': return sorted(cases,key=lambda q:q['id'])
    if panel['panel']!='expanded': raise ValueError('Fresh panel is held out')
    selected=[]
    for kind,count in [('lookup',3),('multi-provision',2),('explicit-reference',2)]:
        pool=sorted([q for q in cases if q['primary_type']==kind],key=lambda q:digest('generation-calibration-v1'+q['id']))
        if len(pool)<count: raise ValueError('Missing approved development strata')
        selected+=pool[:count]
    return sorted(selected,key=lambda q:q['id'])


def runtime(panel,*,cache_only=False):
    store=ExpandedPgIndex(panel['index'],database=panel['database']); store.check()
    if cache_only:
        class Disabled:
            config={**panel['index']['manifest']['embedding_config'],'query_http_attempts':1}
            def query(self,text): raise ValueError('Cached embedding unavailable; live calls disabled')
        provider=Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider=QueryEmbeddings()
    if panel['panel']!='historical': provider.config={**provider.config,'document_http_attempts':1}
    cache=CachedEmbeddings(provider,panel['folder']/'query-vectors',panel['index']['manifest']['dimension'])
    return store,cache
