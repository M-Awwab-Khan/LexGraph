"""Checksum-protected model response cache; no silent retries or fake replay."""
import json
import os
import uuid
from pathlib import Path
from src.ingest.review import digest, normalized_json


def immutable_json(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation is intentional: original attempts cannot be overwritten.
    temporary=path.with_name(path.name+'.write-'+uuid.uuid4().hex)
    try:
        with temporary.open('x') as handle:
            os.chmod(temporary,0o600); handle.write(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
            handle.flush(); os.fsync(handle.fileno())
        os.link(temporary,path)
    finally:
        temporary.unlink(missing_ok=True)


class CachedModel:
    def __init__(self, model, directory, *, cache_only=False):
        self.model=model; self.config=model.config; self.directory=Path(directory)
        self.cache_only=cache_only; self.provider_attempts=0; self.cache_hits=0

    def invoke(self,instructions,data):
        descriptor={'instructions':instructions,'data':data,'model':self.config}
        path=self.directory/(digest(normalized_json(descriptor))+'.json')
        if path.exists():
            record=json.loads(path.read_text())
            if record['descriptor']!=descriptor or record['sha256']!=digest(normalized_json({k:v for k,v in record.items() if k!='sha256'})):
                raise ValueError('Model response cache changed')
            self.cache_hits+=1; return record['response']
        if self.cache_only: raise ValueError('Missing response; live model calls disabled')
        self.provider_attempts+=1
        response=self.model.invoke(instructions,data)
        record={'descriptor':descriptor,'response':response}; record['sha256']=digest(normalized_json(record))
        self.directory.mkdir(parents=True,exist_ok=True)
        temporary=self.directory/(path.stem+'.tmp-'+uuid.uuid4().hex)
        immutable_json(temporary,record); os.replace(temporary,path)
        return response
