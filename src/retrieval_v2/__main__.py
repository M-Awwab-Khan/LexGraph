"""Local JSON CLI over the already approved legacy or expanded corpus."""
import argparse
import json
from pathlib import Path
from src.graph import GraphSnapshot
from src.baseline.index import PgVectorIndex
from src.retrieval.cache import CachedEmbeddings
from .core import Config
from .service import DirectedRetriever

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('question');parser.add_argument('--as-of')
    parser.add_argument('--corpus',choices=['legacy','expanded'],default='expanded')
    parser.add_argument('--budget',type=int,default=16);parser.add_argument('--cache-only',action='store_true');args=parser.parse_args()
    if args.corpus=='expanded':
        from eval.expanded.experiment import approved_inputs,ExpandedPgIndex,DATABASE
        _,_,_,_,snapshot,_=approved_inputs()
        folder=ROOT/'data/processed/evaluation/expanded';index=json.loads((folder/'index.json').read_text())
        store=ExpandedPgIndex(index,database=DATABASE);cache_path=folder/'query-vectors'
    else:
        snapshot=GraphSnapshot.accepted()
        meta=json.loads((ROOT/'docs/flat-index-manifest.json').read_text())
        index=json.loads((ROOT/meta['cache_directory']/'index.json').read_text());store=PgVectorIndex(index)
        cache_path=ROOT/'data/processed/retrieval/query-vectors'
    store.check()
    if args.cache_only:
        class Disabled:
            config={**index['manifest']['embedding_config'],'query_http_attempts':1}
            def query(self,text):raise ValueError('Cached vector unavailable; live calls disabled')
        provider=Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider=QueryEmbeddings()
        provider.config={**index['manifest']['embedding_config'],**provider.config}
    cache=CachedEmbeddings(provider,cache_path,index['manifest']['dimension'])
    retriever=DirectedRetriever(snapshot,store,cache,config=Config(evidence_budget=args.budget))
    out=retriever.retrieve(args.question,args.as_of)
    print(json.dumps(out,indent=2))
    return 1 if out['status']=='error' else 0


if __name__=='__main__':raise SystemExit(main())
