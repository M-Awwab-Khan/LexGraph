#!/usr/bin/env python3
"""Freeze reviewed corpus and embed once; reuse only an exact valid snapshot."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.baseline.corpus import accepted_corpus
from src.baseline.provider import VertexEmbeddings,sanitized_failure
from src.baseline.index import make_index,validate_index,PgVectorIndex,reference_search
from src.ingest.review import normalized_json,digest

def main():
    try:
        corpus=accepted_corpus(ROOT);embedder=VertexEmbeddings()
        cache_id=digest(normalized_json({'corpus':corpus['corpus_sha256'],'embedding':embedder.config}))
        destination=ROOT/'data/processed/baseline'/cache_id;destination.mkdir(parents=True,exist_ok=True)
        cache=destination/'index.json'
        if cache.exists():
            index=json.loads(cache.read_text());validate_index(index)
            if index['manifest']['corpus_sha256']!=corpus['corpus_sha256'] or index['manifest']['embedding_config']!=embedder.config:raise ValueError('Cache configuration changed')
        else:
            index=make_index(corpus,embedder)
            with cache.open('x') as h:h.write(json.dumps(index,indent=2)+'\n')
            with (destination/'corpus.json').open('x') as h:h.write(json.dumps(corpus,indent=2)+'\n')
        store=PgVectorIndex(index);store.load()
        # Non-evaluation query; no held-out questions or gold guides parity check.
        query=embedder.query('Federal executive authority')
        comparisons=[]
        for day in ('2010-04-18','2010-04-19','2017-01-07','2019-01-07','2026-10-11'):
            actual=store.search(query,day);reference=reference_search(index,query,day)
            if [c['id'] for c in actual]!=[c['id'] for c in reference]:raise ValueError('pgvector/reference ranking mismatch')
            if any(abs(a['distance']-b['distance'])>1e-5 for a,b in zip(actual,reference)):raise ValueError('pgvector/reference cosine mismatch')
            comparisons.append({'as_of':day,'retrieved':len(actual),'rank_match':True})
        metadata={'corpus_sha256':corpus['corpus_sha256'],'index_id':index['manifest']['index_id'],'dimension':index['manifest']['dimension'],'evidence_units':len(corpus['evidence_units']),'chunks':len(corpus['chunks']),'parity':comparisons,'cache_directory':str(destination.relative_to(ROOT)),'embedding_events':index['embedding_events'],'query_probe_events':embedder.events}
        (ROOT/'docs/flat-index-manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
        print(json.dumps({'chunks':len(corpus['chunks']),'reviewed_units':len(corpus['evidence_units']),'dimensions':index['manifest']['dimension'],'parity_dates':len(comparisons),'index_id':index['manifest']['index_id']}))
    except Exception as exc:
        print(json.dumps({'failure':sanitized_failure(exc)}));sys.exit(1)
if __name__=='__main__':main()
