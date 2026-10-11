"""Opt-in checks against the isolated local Postgres container."""
import os
import json
from pathlib import Path
import pytest
from src.ingest.load import psql,load
pytestmark=pytest.mark.skipif(os.environ.get("LEXGRAPH_DB_TESTS")!="1",reason="requires local Docker database")
ROOT=Path(__file__).resolve().parents[1]
TABLES=("source_snapshot","source_acquisition","human_review","node","text_version","version_source","amendment_operation","temporal_relation","amendment_instrument","amends","change_event","ingestion_run")
def fingerprint(database="lexgraph_pk_v2"):
    return {t:psql(f"SELECT count(*)||':'||md5(coalesce(string_agg((to_jsonb(r)-'loaded_at')::text, E'\\n' ORDER BY (to_jsonb(r)-'loaded_at')::text),'')) FROM lexgraph.{t} r",database=database) for t in TABLES}
def test_clean_and_repeat_import_equivalence():
    bundle=json.loads((ROOT/"data/processed/ingest/bundle.json").read_text())
    before=fingerprint()
    assert "unchanged" in load(bundle)
    assert fingerprint()==before
    second="lexgraph_pk_v2_repro"
    # New database is created by the documented integration-check command.
    empty=psql("SELECT count(*) FROM pg_tables WHERE schemaname='lexgraph'",database=second)=="0"
    for migration in sorted((ROOT/"migrations").glob("*.sql")):
        psql(migration.read_text(),database=second)
    assert ("loaded" if empty else "unchanged") in load(bundle,database=second)
    assert fingerprint(second)==before
def test_database_temporal_boundaries_and_change_events():
    assert psql("SELECT count(*) FROM lexgraph.text_version WHERE verified AND covered_range @> DATE '2017-01-07' AND node_id='schedule/1/part/I/subpart/III/entry/8' AND state='absent'")=="1"
    assert psql("SELECT count(*) FROM lexgraph.temporal_relation WHERE kind='EXEMPTS' AND covered_from<=DATE '2019-01-07' AND covered_until>DATE '2019-01-07'")=="0"
    assert psql("SELECT count(*) FROM lexgraph.text_version WHERE verified AND covered_range @> DATE '2026-10-11'")=="0"
    assert psql("SELECT count(*) FROM lexgraph.change_event WHERE kind='expiry'")=="5"
    assert psql("SELECT count(*) FROM lexgraph.text_version v WHERE verified AND NOT EXISTS(SELECT 1 FROM lexgraph.change_event e WHERE e.version_id=v.id)")=="0"

@pytest.mark.parametrize("sql,error",[
 ("INSERT INTO lexgraph.node VALUES ('test/event-node','Article','event fixture',NULL,'{}'); INSERT INTO lexgraph.text_version (id,node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,supersedes_id,details) SELECT 'test/no-event','test/event-node',text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,NULL,details FROM lexgraph.text_version WHERE verified LIMIT 1; INSERT INTO lexgraph.version_source SELECT 'test/no-event',sha256,url,locator FROM lexgraph.version_source WHERE version_id=(SELECT details->>'id' FROM lexgraph.text_version WHERE id='test/no-event'); SET CONSTRAINTS ALL IMMEDIATE;","Reviewed version missing dated change event"),
 ("INSERT INTO lexgraph.text_version (id,node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,supersedes_id,details) SELECT 'test/previous',node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_until,covered_until+1,NULL,details FROM lexgraph.text_version WHERE verified ORDER BY covered_from DESC LIMIT 1; INSERT INTO lexgraph.version_source SELECT 'test/previous',sha256,url,locator FROM lexgraph.version_source WHERE version_id=(SELECT id FROM lexgraph.text_version WHERE verified AND id<>'test/previous' ORDER BY covered_from DESC LIMIT 1); SET CONSTRAINTS ALL IMMEDIATE;","Missing chronological predecessor"),
 ("INSERT INTO lexgraph.change_event SELECT 'test/event',v.id,'2010-04-19','amendment','18',r.id,'{}' FROM lexgraph.text_version v CROSS JOIN lexgraph.human_review r WHERE v.tier='C' LIMIT 1; SET CONSTRAINTS ALL IMMEDIATE;","Change event differs"),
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
