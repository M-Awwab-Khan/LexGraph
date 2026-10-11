#!/usr/bin/env python3
"""Write acceptance evidence containing metadata, not redistributed legal text."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.ingest.load import psql
from src.ingest.pipeline import validate_bundle
from src.ingest.sources import SourceCatalog
from src.ingest.review import digest,normalized_json
TABLES=("source_snapshot","source_acquisition","human_review","node","text_version","version_source","amendment_operation","temporal_relation","amendment_instrument","amends","change_event","ingestion_run")
def fingerprint(database):
    return {t:psql(f"SELECT count(*)||':'||md5(coalesce(string_agg((to_jsonb(r)-'loaded_at')::text, E'\\n' ORDER BY (to_jsonb(r)-'loaded_at')::text),'')) FROM lexgraph.{t} r",database=database) for t in TABLES}
def main():
    p=argparse.ArgumentParser();p.add_argument("--database",default="lexgraph_pk_v2");p.add_argument("--reproduction",default="lexgraph_pk_v2_repro");p.add_argument("--output",type=Path,default=ROOT/"docs/ingestion-acceptance.json");a=p.parse_args()
    b=json.loads((ROOT/"data/processed/ingest/bundle.json").read_text());validate_bundle(b)
    if digest(normalized_json({k:v for k,v in b.items() if k!="bundle_sha256"}))!=b["bundle_sha256"]:raise ValueError("Bundle hash mismatch")
    catalog=SourceCatalog(ROOT);inventory=json.loads((ROOT/"docs/source-inventory.json").read_text());catalog.frozen(inventory)
    primary=fingerprint(a.database);reproduction=fingerprint(a.reproduction)
    if primary!=reproduction:raise ValueError("Reproduction logical records differ")
    manifest=psql("SELECT manifest::text FROM lexgraph.ingestion_run WHERE bundle_sha256='"+b["bundle_sha256"]+"'",database=a.database)
    if not manifest:raise ValueError("Bundle has not been loaded")
    report={"spec":"001-schema-ingestion","pipeline_version":b["pipeline_version"],"bundle_sha256":b["bundle_sha256"],"scope":"bounded owner-approved amended-text ingestion, current structural inventory with unverified wording","review_id":b["review"]["review_id"],"source_acquisitions_checked":len(inventory["sources"]),"article_count":b["article_count"],"node_count":len(b["nodes"]),"version_count":len(b["versions"]),"verified_versions":sum(v["verified"] for v in b["versions"]),"tier_counts":{t:sum(v["tier"]==t for v in b["versions"]) for t in "ABCU"},"change_event_count":len(b["change_events"]),"relation_count":len(b["relations"]),"reconciliation":b["reconciliation"],"source_classification":b["source_classification"],"discrepancies":b["discrepancies"],"logical_database_fingerprints":primary,"reproduction_matches":True,"criteria":{"SC-001":"pass: frozen byte/hash/size and provenance guards","SC-002":"pass: primary identity reconciliation; classified omissions, discovery gaps and quarantines","SC-003":"pass: existing approved scope exactly derived from pinned fixture wording/dates","SC-004":"pass: reviewed temporal invariants, dated event links and boundary checks","SC-005":"pass: clean imports equal and repeat imports unchanged","SC-006":"pass: source, review, operation, status, date, coverage and rollback failure guards"},"exclusions":["Current display wording is unverified and not evaluation evidence","No present-day 2026 currency or operational legal-force certification","Article 274 clause numbering and Schedule 4 entry 13 remain quarantined","General unknown/proposed instrument documents do not create dated AMENDS","Whole Schedule and Tier C history are outside approved temporal scope","No retrieval, evaluation harness, model runs or benchmark results"]}
    a.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n");print(json.dumps({k:report[k] for k in ("bundle_sha256","article_count","verified_versions","reproduction_matches")}))
if __name__=="__main__":main()
