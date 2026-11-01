#!/usr/bin/env python3
"""Authorized minimal connectivity checks; no configuration/credential output."""
import json,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.baseline.provider import chat_model,VertexEmbeddings,sanitized_failure

def main():
    report={'recorded_at':datetime.now(timezone.utc).isoformat(),'kind':'live provider connectivity, not benchmark','checks':{},'secret_values_logged':False}
    for name in ('chat','document_embedding','query_embedding'):
        start=time.perf_counter()
        try:
            if name=='chat':
                result=chat_model().invoke('Return only JSON: {"ok": true}.','Connectivity check; no legal question.')
                if json.loads(result['text'])!={'ok':True}:raise ValueError('Unexpected probe output')
                entry={'ok':True,'usage':result['usage'],'cost':None}
            else:
                client=VertexEmbeddings();vector=client.documents(['Constitutional source retrieval connectivity check.'])[0] if name=='document_embedding' else client.query('Constitutional retrieval connectivity check.')
                entry={'ok':True,'dimensions':len(vector),'usage':client.events,'cost':None}
        except Exception as exc:entry={'ok':False,'failure':sanitized_failure(exc),'cost':None}
        entry['elapsed_seconds']=time.perf_counter()-start;report['checks'][name]=entry
        print(json.dumps({'check':name,'ok':entry['ok'],'failure':entry.get('failure')}),flush=True)
    p=ROOT/'data/processed/baseline';p.mkdir(parents=True,exist_ok=True)
    dest=p/('connectivity-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    dest.write_text(json.dumps(report,indent=2)+'\n')
    if not all(x['ok'] for x in report['checks'].values()):sys.exit(1)
if __name__=='__main__':main()
