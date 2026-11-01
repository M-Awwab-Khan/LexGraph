"""Sequential, resumable document embeddings with one HTTP attempt per call."""
import json
import os
from pathlib import Path
import time
from src.retrieval.provider import QueryEmbeddings
from src.ingest.review import digest, normalized_json
from src.baseline.index import vectors_valid


class SequentialDocuments(QueryEmbeddings):
    def __init__(self, directory, pause=3):
        super().__init__()
        self.directory = Path(directory); self.pause = pause; self.calls = 0
        self.config = {**self.config, 'document_http_attempts': 1}

    def documents(self, texts):
        vectors = []
        for position, text in enumerate(texts):
            descriptor = {'text': text, 'config': self.config, 'task': 'RETRIEVAL_DOCUMENT'}
            key = digest(normalized_json(descriptor)); path = self.directory / (key + '.json')
            if path.exists():
                record = json.loads(path.read_text())
                if record['descriptor'] != descriptor or record['sha256'] != digest(normalized_json({k: v for k, v in record.items() if k != 'sha256'})):
                    raise ValueError('Document embedding cache changed')
                vector = record['vector']
            else:
                if self.calls: time.sleep(self.pause)
                self.calls += 1
                if self.genai:
                    from google.genai import types
                    response = self.genai.models.embed_content(model=self.model, contents=text,
                        config=types.EmbedContentConfig(task_type='RETRIEVAL_DOCUMENT', auto_truncate=False,
                            http_options=types.HttpOptions(timeout=60000, retry_options=types.HttpRetryOptions(attempts=1))))
                    if not response.embeddings or len(response.embeddings) != 1:
                        raise ValueError('Unexpected document embedding response')
                    vector = list(response.embeddings[0].values)
                else:
                    vector = self._embed([text], 'RETRIEVAL_DOCUMENT')[0]
                vectors_valid([vector], 1)
                record = {'descriptor': descriptor, 'vector': vector}
                record['sha256'] = digest(normalized_json(record))
                self.directory.mkdir(parents=True, exist_ok=True)
                temporary = path.with_suffix('.tmp')
                temporary.write_text(json.dumps(record) + '\n'); os.chmod(temporary, 0o600)
                os.replace(temporary, path)
            vectors_valid([vector], 1); vectors.append(vector)
            print(json.dumps({'document': position + 1, 'total': len(texts), 'live_calls': self.calls}), flush=True)
        return vectors
