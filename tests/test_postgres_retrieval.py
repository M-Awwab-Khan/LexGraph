"""Live stored-vector parity using existing vectors; no provider calls."""
import json,os
from pathlib import Path
import pytest
from src.graph import GraphSnapshot,PostgresGraphStore
from src.retrieval import GraphRetriever
from src.retrieval.index import ReferenceIndex
from src.baseline.index import PgVectorIndex
from eval.graph.evaluate import database_fingerprint

pytestmark=pytest.mark.skipif(os.environ.get('LEXGRAPH_DB_TESTS')!='1',reason='requires local Docker database')
ROOT=Path(__file__).resolve().parents[1]


def test_existing_stored_vectors_expand_identically_without_database_writes():
    before=database_fingerprint();expected=GraphSnapshot.accepted();live=PostgresGraphStore.snapshot(expected)
    metadata=json.loads((ROOT/'docs/flat-index-manifest.json').read_text());index=json.loads((ROOT/metadata['cache_directory']/'index.json').read_text())
    class NoModel:
        config=index['manifest']['embedding_config']
        def query(self,q):raise AssertionError('No provider needed for stored-vector parity')
    stored=PgVectorIndex(index);stored.check()
    api=GraphRetriever(live,stored,NoModel());ref=GraphRetriever(expected,ReferenceIndex(index),NoModel())
    for day in ('2010-04-18','2010-04-19','2015-01-07','2017-01-07','2019-01-07'):
        vector=next(v for c,v in zip(index['chunks'],index['vectors']) if c['covered_from']<=day<c['covered_until'])
        actual=api.retrieve_vector('synthetic parity request',vector,as_of=day);reference=ref.retrieve_vector('synthetic parity request',vector,as_of=day)
        assert actual['evidence_ids']==reference['evidence_ids'] and actual['logical_sha256']==reference['logical_sha256']
        assert [s['version_id'] for s in actual['seeds']]==[s['version_id'] for s in reference['seeds']]
    assert database_fingerprint()==before
