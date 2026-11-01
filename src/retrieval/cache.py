"""Local checksum-protected actual query embeddings; no implicit retries."""
import json
import os
from pathlib import Path
import uuid
from src.baseline.index import vectors_valid
from src.ingest.review import digest, normalized_json


class CachedEmbeddings:
    def __init__(self, embedder, directory, dimension):
        self.embedder = embedder; self.directory = Path(directory); self.dimension = dimension
        self.config = embedder.config.copy(); self.events = []; self.provider_attempts = 0; self.last_vector = None

    def query(self, question):
        descriptor = {'question':question,'embedding':self.config,'task':'RETRIEVAL_QUERY','dimension':self.dimension}
        key = digest(normalized_json(descriptor)); path = self.directory / (key + '.json')
        if path.exists():
            record = json.loads(path.read_text()); unsigned = {k:v for k,v in record.items() if k != 'sha256'}
            if record['sha256'] != digest(normalized_json(unsigned)) or record['descriptor'] != descriptor:
                raise ValueError('Query embedding cache changed')
            vector = record['vector']; cached = True
        else:
            start = len(getattr(self.embedder,'events',[]))
            self.provider_attempts += 1
            vector = self.embedder.query(question); cached = False
            if vectors_valid([vector],1) != self.dimension: raise ValueError('Query embedding dimension differs')
            record = {'descriptor':descriptor,'vector':vector,'provider_events':getattr(self.embedder,'events',[])[start:]}
            record['sha256'] = digest(normalized_json(record))
            self.directory.mkdir(parents=True,exist_ok=True)
            temporary = self.directory / (key + '.tmp-' + uuid.uuid4().hex)
            temporary.write_text(json.dumps(record,indent=2)+'\n'); os.chmod(temporary,0o600); os.replace(temporary,path)
        if vectors_valid([vector],1) != self.dimension: raise ValueError('Query embedding dimension differs')
        self.last_vector = list(vector)
        self.events.append({'cache_key':key,'vector_sha256':digest(normalized_json(vector)), 'cache_hit':cached,
                            'provider_events':[] if cached else record['provider_events'], 'cost':None})
        return list(vector)
