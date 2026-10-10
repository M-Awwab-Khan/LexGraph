"""Opt-in checks against the isolated local Postgres container."""
import os
import json
from pathlib import Path
import pytest
from src.ingest.load import psql,load
pytestmark=pytest.mark.skipif(os.environ.get("LEXGRAPH_DB_TESTS")!="1",reason="requires local Docker database")
ROOT=Path(__file__).resolve().parents[1]
TABLES=("source_snapshot","source_acquisition","human_review","node","text_version","version_source","amendment_operation","temporal_relation","amendment_instrument","amends")
def fingerprint(database="lexgraph_pk"):
    return {t:psql(f"SELECT count(*)||':'||md5(coalesce(string_agg(row_to_json(r)::text, E'\\n' ORDER BY row_to_json(r)::text),'')) FROM lexgraph.{t} r",database=database) for t in TABLES}
def test_clean_and_repeat_import_equivalence():
    bundle=json.loads((ROOT/"data/processed/ingest/bundle.json").read_text())
    before=fingerprint()
    assert "unchanged" in load(bundle)
    assert fingerprint()==before
    second="lexgraph_pk_repro"
    # New database is created by the documented integration-check command.
    empty=psql("SELECT count(*) FROM pg_tables WHERE schemaname='lexgraph'",database=second)=="0"
    for migration in sorted((ROOT/"migrations").glob("*.sql")):
        psql(migration.read_text(),database=second)
    assert ("loaded" if empty else "unchanged") in load(bundle,database=second)
    assert fingerprint(second)==before
@pytest.mark.parametrize("sql,error",[
 ("INSERT INTO lexgraph.node VALUES ('test/a','Clause','a','test/b','{}'),('test/b','Clause','b','test/a','{}'); SET CONSTRAINTS ALL IMMEDIATE;","Hierarchy cycle"),
 ("INSERT INTO lexgraph.node VALUES ('test/dangling','Clause','a','test/missing','{}'); SET CONSTRAINTS ALL IMMEDIATE;","foreign key"),
 ("UPDATE lexgraph.text_version SET verified=true WHERE tier='C';","Immutable"),
 ("INSERT INTO lexgraph.text_version (id,node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,supersedes_id,details) SELECT 'test/overlap',node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,supersedes_id,details FROM lexgraph.text_version WHERE verified LIMIT 1;","exclusion constraint"),
 ("INSERT INTO lexgraph.amends SELECT operation_id,'article/8',instrument_id,'1999-01-01'::date FROM lexgraph.amends LIMIT 1; SET CONSTRAINTS ALL IMMEDIATE;","dated enacted instrument"),
 ("INSERT INTO lexgraph.amendment_instrument SELECT 'test/proposed','proposed',assent_on,effective_on,published_on,sunset_exclusive,review_id,attributes FROM lexgraph.amendment_instrument LIMIT 1;","check constraint"),
])
def test_database_rejects_invalid_transaction(sql,error):
    before=fingerprint()
    with pytest.raises(RuntimeError,match=error):
        psql("BEGIN; INSERT INTO lexgraph.node VALUES ('test/rollback','Clause','rollback',NULL,'{}'); "+sql+" COMMIT;")
    assert fingerprint()==before
