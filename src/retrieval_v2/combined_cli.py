"""Local approved combined-corpus adapter; frozen retrieval behavior unchanged."""
import argparse
import json
from pathlib import Path
from eval.retrieval_v2.confirmation import inputs,DATABASE
from eval.expanded.experiment import ExpandedPgIndex,check_corpus
from src.retrieval.cache import CachedEmbeddings
from .core import Config
from .service import DirectedRetriever

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('question');parser.add_argument('--as-of')
    parser.add_argument('--budget',type=int,default=16);parser.add_argument('--cache-only',action='store_true');args=parser.parse_args()
    _,_,_,_,_,snapshot,corpus=inputs()
    folder=ROOT/'data/processed/evaluation/directed-fresh';index=json.loads((folder/'index.json').read_text())
    check_corpus(index,corpus);store=ExpandedPgIndex(index,database=DATABASE);store.check()
    selected=json.loads((ROOT/'eval/retrieval_v2/selected.json').read_text())['config']
    if args.cache_only:
        class Disabled:
            config=index['manifest']['embedding_config']
            def query(self,text):raise ValueError('Cached vector unavailable; live calls disabled')
        provider=Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider=QueryEmbeddings();provider.config={**provider.config,'document_http_attempts':1}
    cache=CachedEmbeddings(provider,folder/'query-vectors',index['manifest']['dimension'])
    config=Config(evidence_budget=args.budget,reference_first=selected['reference_first'],entry_k=selected['entry_k'],max_hops=selected['max_hops'],node_limit=selected['node_limit'])
    result=DirectedRetriever(snapshot,store,cache,config=config).retrieve(args.question,args.as_of)
    print(json.dumps(result,indent=2))
    return 1 if result['status']=='error' else 0


if __name__=='__main__':raise SystemExit(main())
