"""Transactional bundle loader via container-local psql; no exposed DB port."""
import argparse
import base64
import json
import subprocess
from pathlib import Path
from .pipeline import validate_bundle
from .review import digest,normalized_json

CONTAINER="lexgraph-pk-db"

def psql(sql,container=CONTAINER,database="lexgraph_pk_v2"):
    command=["docker","exec","-i",container,"psql","-X","-v","ON_ERROR_STOP=1","-U","lexgraph","-d",database,"-qAt"]
    result=subprocess.run(command,input=sql,text=True,capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()

def load(bundle,container=CONTAINER,database="lexgraph_pk_v2"):
    validate_bundle(bundle)
    unhashed={k:v for k,v in bundle.items() if k!="bundle_sha256"}
    if digest(normalized_json(unhashed))!=bundle["bundle_sha256"]:raise ValueError("Bundle hash mismatch")
    # Base64 uses no quote/dollar delimiters and cannot inject SQL through text.
    encoded=base64.b64encode(normalized_json(bundle).encode()).decode()
    return psql(f"BEGIN; SELECT lexgraph.ingest(convert_from(decode('{encoded}','base64'),'UTF8')::jsonb); SELECT lexgraph.ingest_dated_instruments(convert_from(decode('{encoded}','base64'),'UTF8')::jsonb); SELECT lexgraph.ingest_change_events(convert_from(decode('{encoded}','base64'),'UTF8')::jsonb); COMMIT;",container,database)

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--bundle",type=Path,default=Path("data/processed/ingest/bundle.json"));parser.add_argument("--container",default=CONTAINER);parser.add_argument("--database",default="lexgraph_pk_v2");parser.add_argument("--migrate",action="store_true");args=parser.parse_args()
    if args.migrate:
        for migration in sorted(Path("migrations").glob("*.sql")):
            psql(migration.read_text(),args.container,args.database)
    bundle=json.loads(args.bundle.read_text());print(load(bundle,args.container,args.database))

if __name__=="__main__":main()
