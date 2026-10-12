"""Read-only live query parity; preserve both graph and baseline tables."""
import json
import os
from pathlib import Path
import pytest

from eval.graph.evaluate import evaluate, database_fingerprint
from src.graph import GraphAPI, GraphSnapshot, PostgresGraphStore
from src.ingest.load import psql

pytestmark = pytest.mark.skipif(os.environ.get('LEXGRAPH_DB_TESTS') != '1', reason='requires local Docker database')
ROOT = Path(__file__).resolve().parents[1]


fingerprint = database_fingerprint


def test_postgres_queries_match_bundle_and_do_not_write():
    before = fingerprint()
    bundle = GraphSnapshot.accepted()
    live = PostgresGraphStore.snapshot(bundle)
    pack = json.loads((ROOT / 'eval/graph/cases.json').read_text())
    reference = evaluate(GraphAPI(bundle), pack)
    actual = evaluate(GraphAPI(live), pack)
    assert reference == actual and actual['passed'] == actual['attempted'] == 85
    assert fingerprint() == before


def test_reproduced_database_has_identical_query_snapshot():
    bundle = GraphSnapshot.accepted()
    actual = PostgresGraphStore.snapshot(bundle, database='lexgraph_pk_v2_repro')
    assert actual.sha256 == bundle.sha256
