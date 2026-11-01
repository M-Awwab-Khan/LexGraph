"""JSON graph-retrieval CLI; embeddings only, never generated legal answers."""
import argparse,json,sys
from pathlib import Path
from . import GraphRetriever,RetrievalConfig
from .cache import CachedEmbeddings
from .index import ReferenceIndex
from .service import failure
from src.graph import GraphSnapshot,PostgresGraphStore
from src.baseline.index import PgVectorIndex

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question'); parser.add_argument('--as-of')
    parser.add_argument('--store',choices=('postgres','bundle'),default='postgres')
    parser.add_argument('--entry-k',type=int,default=3); parser.add_argument('--max-hops',type=int,default=2)
    parser.add_argument('--evidence-budget',type=int,default=16); parser.add_argument('--node-limit',type=int,default=64)
    args = parser.parse_args()
    try:
        from .dates import resolve_date
        snapshot = GraphSnapshot.accepted()
        resolved = resolve_date(args.question,snapshot._instruments,as_of=args.as_of)
        config = RetrievalConfig(args.entry_k,args.max_hops,args.evidence_budget,args.node_limit)
        metadata = json.loads((ROOT/'docs/flat-index-manifest.json').read_text())
        index = json.loads((ROOT/metadata['cache_directory']/'index.json').read_text())
        if index['manifest']['index_id'] != metadata['index_id']: raise ValueError('Accepted vector index changed')
        # Unknown global coverage can be checked without credentials or a live DB.
        class Disabled:
            config = index['manifest']['embedding_config']
            def query(self,question): raise ValueError('Embedding provider disabled')
        from .index import EntrySearch
        reference = ReferenceIndex(index)
        entry = EntrySearch(reference,snapshot)
        if resolved['resolution']=='unsupported-today' or not entry.covered(resolved['as_of']):
            result = GraphRetriever(snapshot,reference,Disabled(),config=config).retrieve(args.question,args.as_of)
        else:
            if args.store=='postgres':
                snapshot = PostgresGraphStore.snapshot(snapshot); store = PgVectorIndex(index); store.check()
            else: store = reference
            from .provider import QueryEmbeddings
            embedder = CachedEmbeddings(QueryEmbeddings(),ROOT/'data/processed/retrieval/query-vectors',metadata['dimension'])
            result = GraphRetriever(snapshot,store,embedder,config=config).retrieve(args.question,args.as_of)
        print(json.dumps(result,sort_keys=True,ensure_ascii=False))
        return 1 if result['status']=='error' else 0
    except Exception as exc:
        print(json.dumps({'status':'error','error':failure(exc)})); return 1


if __name__=='__main__': sys.exit(main())
