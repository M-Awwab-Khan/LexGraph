"""Spec 001 tests: pinned review, structural boundaries and temporal failures."""
import copy
import json
from pathlib import Path
import sys
import pytest
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.ingest.pipeline import build,validate_bundle
from src.ingest.parser import parse_article_page
from src.ingest.review import validate_review
from src.ingest.sources import SourceCatalog,SourceError
from src.ingest.operations import substitute,insert_after,omit

@pytest.fixture(scope="module")
def bundle():return build(ROOT)

def test_full_inventory_and_tier_policy(bundle):
    assert bundle["article_count"]==329
    assert sum(n["kind"]=="Article" for n in bundle["nodes"])==329
    assert sum(n["kind"]=="Part" for n in bundle["nodes"])==12
    assert sum(n["kind"]=="Schedule" for n in bundle["nodes"])==7
    assert {n["id"] for n in bundle["nodes"] if n["id"].startswith("article/175") and n["kind"]=="Article"} >= {"article/175B","article/175L"}
    assert {v["tier"]:sum(w["tier"]==v["tier"] for w in bundle["versions"]) for v in bundle["versions"]}["A"]==7
    assert sum(v["tier"]=="B" for v in bundle["versions"])==18
    assert all(not v["verified"] and not v["eval_eligible"] and v["covered_from"] is None for v in bundle["versions"] if v["tier"] in ("C","U"))
    assert not any(n["kind"]=="CaseLaw" for n in bundle["nodes"])

def test_article7_parent_and_footnotes(bundle):
    nodes={n["id"]:n for n in bundle["nodes"]}
    assert nodes["article/7"]["parent"]=="part/2"
    assert nodes["article/90"]["parent"]=="part/3/chapter/3"
    assert len([n for n in nodes if n=="article/90"])==1
    assert nodes["article/8/clause/3/b/i"]["parent"]=="article/8/clause/3/b"
    assert any(d["type"]=="clause-extraction-stopped" and d["node_id"]=="article/274" for d in bundle["discrepancies"])
    assert not any(n.startswith("article/274/clause/") for n in nodes)

def test_no_coverage_extrapolation_and_expiry(bundle):
    def at(node,day):return [v for v in bundle["versions"] if v["node_id"]==node and v["verified"] and v["covered_from"]<=day<v["covered_until"]]
    assert not at("article/6","1985-03-02")
    assert not at("article/6","2010-04-17")
    assert len(at("article/6","2010-04-18"))==1
    assert "or collaborating" not in at("article/6","2010-04-18")[0]["text"]
    assert "or collaborating" in at("article/6","2010-04-19")[0]["text"]
    assert not at("article/6","2010-04-20")
    p="article/175/clause/3/proviso"
    assert at(p,"2015-01-06")[0]["state"]=="absent"
    assert "6, 7, 8 and 9" in at(p,"2017-01-06")[0]["text"]
    assert "6 and 7" in at(p,"2017-01-07")[0]["text"]
    assert at(p,"2019-01-07")[0]["state"]=="absent"
    assert not at(p,"2025-11-22")
    assert "Federal Constitutional Court" in at("article/175/clause/1","2025-11-13")[0]["text"]
    assert "Provided that" not in at("article/175/clause/1","2015-01-07")[0]["text"]

def test_schedule_qualifiers_and_dated_instruments(bundle):
    rel=[r for r in bundle["relations"] if r["kind"]=="EXEMPTS"]
    assert len(rel)==6
    entry7=next(r for r in rel if r["from_node"].endswith("/entry/7") and r["covered_from"]=="2017-01-07")
    assert entry7["scope"]["target_clauses"]==["1","2"]
    assert "only to the extent" in entry7["scope"]["qualification"]
    assert not any(r["covered_from"]>="2019-01-07" for r in rel)
    i=next(i for i in bundle["instruments"] if i["id"]=="23")
    assert i["assent_on"]=="2017-03-30" and i["effective_on"]=="2017-01-07"
    assert i["sunset_exclusive"]=="2019-01-07"

def test_deterministic_clean_build(bundle):
    second=build(ROOT)
    assert second==bundle

def test_modified_owner_approved_wording_is_rejected():
    c=json.loads((ROOT/"data/processed/spike/candidates.json").read_text());r=json.loads((ROOT/"docs/reviews/owner-2026-10-10.json").read_text())
    c["versions"][0]["text"]+=" unsourced words"
    with pytest.raises(ValueError,match="modified text/date"):validate_review(c,r,SourceCatalog(ROOT))

@pytest.mark.parametrize("mutate,error",[
 (lambda b:b["versions"].append(copy.deepcopy(b["versions"][0])),"Duplicate version"),
 (lambda b:b["nodes"][0].update(parent=b["nodes"][0]["id"]),"Hierarchy cycle"),
 (lambda b:next(v for v in b["versions"] if v["tier"]=="C").update(eval_eligible=True),"Tier C"),
 (lambda b:next(v for v in b["versions"] if v["tier"]=="A").update(sources=[]),"Missing version provenance"),
 (lambda b:b["instruments"][0].update(kind="proposed"),"Undated or proposed"),
 (lambda b:b["operations"][0].update(effective_on="1999-01-01"),"Undated amendment"),
 (lambda b:b["relations"][0].update(to_node="article/missing"),"Dangling relation"),
 (lambda b:next(v for v in b["versions"] if v["tier"]=="A").update(text="invented"),"Text hash mismatch")
])
def test_bundle_failure_guards(bundle,mutate,error):
    b=copy.deepcopy(bundle);mutate(b)
    with pytest.raises(ValueError,match=error):validate_bundle(b)

def test_overlap_and_predecessor_failure(bundle):
    b=copy.deepcopy(bundle);items=sorted([v for v in b["versions"] if v["node_id"]=="article/6" and v["verified"]],key=lambda v:v["covered_from"])
    items[0]["covered_until"]="2010-04-20"
    with pytest.raises(ValueError,match="Overlapping"):validate_bundle(b)
    items[0]["covered_until"]="2010-04-19";items[1]["supersedes"]=None
    with pytest.raises(ValueError,match="Missing chronological"):validate_bundle(b)

def test_exact_amendment_operations():
    assert substitute("five years","five","fourteen")=="fourteen years"
    assert insert_after("word end","word"," inserted")=="word inserted end"
    assert omit("old new","old ")=="new"
    for text,old in [("five five","five"),("three","five")]:
        with pytest.raises(ValueError):substitute(text,old,"fourteen")


def test_primary_reconciliation_and_document_contexts(bundle):
    r=bundle["reconciliation"]
    assert r["original_discovery_count"]==308 and r["publisher_article_count"]==312 and r["primary_article_count"]==329
    assert sum(x["classification"]=="primary-inactive-not-displayed-in-HTML" for x in r["articles"])==17
    nodes={n["id"]:n for n in bundle["nodes"]}
    assert nodes["article/203DD"]["parent"]=="part/7/chapter/3A"
    assert nodes["article/184"]["status"]=="inactive-primary-display"
    assert not nodes["article/63"].get("clause_parse_error")
    assert not nodes["article/260"].get("clause_parse_error")
    assert nodes["article/63/clause/1/proviso-l/i"]["parent"]=="article/63/clause/1/proviso-l"
    assert sum('/definition-' in n for n in nodes)>=8
    assert {nodes[x]["kind"] for x in ("preamble","annex/objectives-resolution")}=={"Preamble","Annex"}
    assert any(d["type"]=="schedule-entry-quarantined" for d in bundle["discrepancies"])
    assert len(bundle["operation_replay"]["recipes"])==8
    assert len(bundle["change_events"])==25

def test_approved_text_cannot_be_rewritten_with_new_hash(bundle):
    from src.ingest.review import digest
    b=copy.deepcopy(bundle);v=next(v for v in b["versions"] if v["verified"])
    v["text"]+=" unsupported";v["text_sha256"]=digest(v["text"])
    with pytest.raises(ValueError,match="approved derivation"):validate_bundle(b)

def test_source_url_mismatch_and_incomplete_change_events(bundle):
    b=copy.deepcopy(bundle);b["operations"][0]["sources"][0]["url"]="https://example.invalid/"
    with pytest.raises(ValueError,match="URL/hash"):validate_bundle(b)
    b=copy.deepcopy(bundle);b["change_events"].pop()
    with pytest.raises(ValueError,match="Incomplete change event"):validate_bundle(b)

def test_explicit_operation_recipe_atomic_failure():
    from src.ingest.operations import apply_operations
    common={"sources":[{"url":"fixture","locator":"test"}],"effective_on":"2010-04-19"}
    assert apply_operations("a a",[{**common,"kind":"global_substitute","old":"a","new":"b","occurrences":2}])=="b b"
    assert apply_operations("(1) old",[{**common,"kind":"renumber","old":"(1)","new":"(2)"},{**common,"kind":"replace_whole","old":"(2) old","new":"new article"}])=="new article"
    original="a"
    with pytest.raises(ValueError,match="precondition"):apply_operations(original,[{**common,"kind":"substitute","old":"a","new":"b"},{**common,"kind":"omit","old":"missing"}])
    assert original=="a"
    with pytest.raises(ValueError,match="Unsupported"):apply_operations("a",[{**common,"kind":"guess"}])
