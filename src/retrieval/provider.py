"""Authorized replaceable Vertex query embeddings with one HTTP attempt."""
from src.baseline.provider import VertexEmbeddings


class QueryEmbeddings(VertexEmbeddings):
    def __init__(self):
        super().__init__()
        self.config = {**self.config, 'query_http_attempts': 1}

    def query(self, text):
        if not self.genai:
            return super().query(text)
        from google.genai import types
        result = self.genai.models.embed_content(
            model=self.model, contents=text,
            config=types.EmbedContentConfig(task_type='RETRIEVAL_QUERY', auto_truncate=False,
                http_options=types.HttpOptions(timeout=60000, retry_options=types.HttpRetryOptions(attempts=1))))
        if not result.embeddings or len(result.embeddings) != 1:
            raise ValueError('Unexpected query embedding response count')
        self.events.append({'task':'RETRIEVAL_QUERY','count':1,'input_tokens':None,'cost':None})
        return list(result.embeddings[0].values)
