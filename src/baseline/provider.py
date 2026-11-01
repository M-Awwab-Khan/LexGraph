"""Replaceable model/embedding clients; credential values never logged."""
import json
import os
from pathlib import Path
from typing import Protocol
from dotenv import load_dotenv
from eval.harness.models import ModelInterface, google_client

ROOT=Path(__file__).resolve().parents[2]

def settings():
    load_dotenv(ROOT/'.env',override=False)
    keys=('GOOGLE_CLOUD_PROJECT','GOOGLE_CLOUD_LOCATION','GOOGLE_VERTEX_CHAT_MODEL','GOOGLE_VERTEX_EMBEDDING_MODEL')
    if any(not os.environ.get(k) for k in keys):raise ValueError('Missing required Vertex configuration')
    return {k:os.environ[k] for k in keys}

class Embeddings(Protocol):
    config:dict
    def documents(self,texts:list[str])->list[list[float]]:...
    def query(self,text:str)->list[float]:...

class VertexEmbeddings:
    def __init__(self,config=None):
        from google.auth import default
        from google.auth.transport.requests import AuthorizedSession
        s=config or settings()
        self.model=s['GOOGLE_VERTEX_EMBEDDING_MODEL']
        self.project=s['GOOGLE_CLOUD_PROJECT'];self.location=s['GOOGLE_CLOUD_LOCATION']
        credentials,_=default(scopes=['https://www.googleapis.com/auth/cloud-platform'])
        self.session=AuthorizedSession(credentials)
        self.config={'provider':'Vertex AI','model':self.model,'document_task':'RETRIEVAL_DOCUMENT','query_task':'RETRIEVAL_QUERY','timeout':60,'auto_truncate':False,'dimension':'provider default'}
        self.events=[]
        self.genai=None
        if self.model.startswith('gemini-embedding'):
            from google import genai
            self.genai=genai.Client(vertexai=True,project=self.project,location=self.location,credentials=credentials,http_options={'timeout':60000})
    def _embed(self,texts,task):
        if self.genai:
            from google.genai import types
            vectors=[]
            for text in texts:
                r=self.genai.models.embed_content(model=self.model,contents=text,config=types.EmbedContentConfig(task_type=task,auto_truncate=False))
                vectors.append(r.embeddings[0].values)
                self.events.append({'task':task,'count':1,'input_tokens':None,'cost':None})
            return vectors
        host='aiplatform.googleapis.com' if self.location=='global' else self.location+'-aiplatform.googleapis.com'
        url=f'https://{host}/v1/projects/{self.project}/locations/{self.location}/publishers/google/models/{self.model}:predict'
        vectors=[]
        for start in range(0,len(texts),5):
            batch=texts[start:start+5]
            response=self.session.post(url,json={'instances':[{'content':text,'task_type':task} for text in batch],'parameters':{'autoTruncate':False}},timeout=60)
            if response.status_code!=200:raise RuntimeError('Vertex embeddings HTTP '+str(response.status_code))
            body=response.json();predictions=body.get('predictions',[])
            if len(predictions)!=len(batch):raise ValueError('Unexpected embedding response count')
            for item in predictions:
                embedding=item['embeddings']
                if embedding.get('statistics',{}).get('truncated'):raise ValueError('Provider truncated embedding input')
                vectors.append(embedding['values'])
            self.events.append({'task':task,'count':len(batch),'input_tokens':sum(item['embeddings'].get('statistics',{}).get('token_count',0) for item in predictions),'cost':None})
        return vectors
    def documents(self,texts):return self._embed(texts,'RETRIEVAL_DOCUMENT')
    def query(self,text):return self._embed([text],'RETRIEVAL_QUERY')[0]

def chat_model(config=None):
    s=config or settings()
    model=s['GOOGLE_VERTEX_CHAT_MODEL']
    client=google_client(model=model,backend='vertex',project=s['GOOGLE_CLOUD_PROJECT'],location=s['GOOGLE_CLOUD_LOCATION'])
    return ModelInterface(client,provider='Vertex AI',model=model)

def sanitized_failure(exc):
    status=getattr(exc,'code',None)
    if callable(status):
        try:status=status().name
        except Exception:status=None
    if not isinstance(status,(str,int)):status=None
    # Never include SDK error bodies, request URLs, tokens or credentials.
    return {'exception_type':type(exc).__name__,'status':status}
