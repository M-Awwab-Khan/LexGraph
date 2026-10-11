"""Immutable vector snapshots and exact dated pgvector retrieval."""
import base64
import json
import math
from datetime import date
from pathlib import Path
from src.ingest.review import digest,normalized_json
from src.ingest.load import psql

SCHEMA="""
CREATE SCHEMA IF NOT EXISTS baseline;
CREATE TABLE IF NOT EXISTS baseline.vector_index (
 id text PRIMARY KEY, corpus_sha256 text NOT NULL, dimension integer NOT NULL CHECK(dimension>0),
 manifest jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS baseline.chunk (
 index_id text NOT NULL REFERENCES baseline.vector_index(id), id text NOT NULL,
 covered_from date NOT NULL, covered_until date NOT NULL,
 content jsonb NOT NULL, embedding vector NOT NULL,
 PRIMARY KEY(index_id,id), CHECK(covered_from<covered_until));
"""

def vectors_valid(vectors,count):
    if not isinstance(vectors,list) or len(vectors)!=count or not count:raise ValueError('Invalid vector count')
    dim=len(vectors[0]) if isinstance(vectors[0],list) else 0
    if not dim:raise ValueError('Empty vector')
    for vector in vectors:
        if not isinstance(vector,list) or len(vector)!=dim or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in vector):raise ValueError('Invalid vector dimensions/values')
        if not any(vector):raise ValueError('Zero vector')
    return dim

def vector_text(vector):return '['+','.join(format(float(x),'.17g') for x in vector)+']'

def make_index(corpus,embedder):
    texts=[c['label']+'\n'+c['text'] for c in corpus['chunks']]
    vectors=embedder.documents(texts);dimension=vectors_valid(vectors,len(texts))
    manifest={'corpus_sha256':corpus['corpus_sha256'],'embedding_config':embedder.config,
              'dimension':dimension,'chunk_ids':[c['id'] for c in corpus['chunks']],
              'vectors_sha256':digest(normalized_json(vectors))}
    manifest['index_id']=digest(normalized_json(manifest))
    return {'manifest':manifest,'chunks':corpus['chunks'],'vectors':vectors,
            'embedding_events':list(getattr(embedder,'events',[]))}

def validate_index(index):
    manifest=index['manifest'];vectors=index['vectors'];chunks=index['chunks']
    if vectors_valid(vectors,len(chunks))!=manifest['dimension']:raise ValueError('Index dimension mismatch')
    if manifest['chunk_ids']!=[c['id'] for c in chunks] or len({c['id'] for c in chunks})!=len(chunks):raise ValueError('Chunk identities mismatch')
    if digest(normalized_json(vectors))!=manifest['vectors_sha256']:raise ValueError('Vector cache changed')
    unsigned={k:v for k,v in manifest.items() if k!='index_id'}
    if digest(normalized_json(unsigned))!=manifest['index_id']:raise ValueError('Index manifest changed')
    for c in chunks:
        unsigned={k:v for k,v in c.items() if k!='id'}
        if c['id']!='chunk/'+digest(normalized_json(unsigned)) or digest(c['text'])!=c['text_sha256']:raise ValueError('Chunk content changed')
    return True

def reference_search(index,query,day,limit=16):
    validate_index(index);date.fromisoformat(day)
    if vectors_valid([query],1)!=index['manifest']['dimension']:raise ValueError('Query dimension mismatch')
    def cosine(v):return sum(a*b for a,b in zip(v,query))/(math.sqrt(sum(a*a for a in v))*math.sqrt(sum(a*a for a in query)))
    ranked=[(1-cosine(v),c['id'],c) for c,v in zip(index['chunks'],index['vectors']) if c['covered_from']<=day<c['covered_until']]
    return [{**c,'distance':distance} for distance,_,c in sorted(ranked,key=lambda x:(x[0],x[1]))[:limit]]

class PgVectorIndex:
    def __init__(self,index,database='lexgraph_pk_v2',sql=psql):
        validate_index(index);self.index=index;self.database=database;self.sql=sql
    def _sql(self,statement):return self.sql(statement,database=self.database)
    def load(self):
        manifest=self.index['manifest'];identity=manifest['index_id']
        payload={'manifest':manifest,'rows':[{'content':c,'embedding':vector_text(v)} for c,v in zip(self.index['chunks'],self.index['vectors'])]}
        encoded=base64.b64encode(normalized_json(payload).encode()).decode()
        statement=SCHEMA+f"""
BEGIN;
SELECT pg_advisory_xact_lock(hashtext('baseline-vector-index'));
CREATE TEMP TABLE payload AS SELECT convert_from(decode('{encoded}','base64'),'UTF8')::jsonb AS j;
INSERT INTO baseline.vector_index SELECT j->'manifest'->>'index_id',j->'manifest'->>'corpus_sha256',(j->'manifest'->>'dimension')::int,j->'manifest' FROM payload ON CONFLICT DO NOTHING;
INSERT INTO baseline.chunk SELECT '{identity}',r->'content'->>'id',(r->'content'->>'covered_from')::date,(r->'content'->>'covered_until')::date,r->'content',(r->>'embedding')::vector FROM payload,jsonb_array_elements(j->'rows') r ON CONFLICT DO NOTHING;
COMMIT;
"""
        self._sql(statement)
        self.check()
    def check(self):
        identity=self.index['manifest']['index_id']
        actual=json.loads(self._sql(f"SELECT json_build_object('manifest',(SELECT manifest FROM baseline.vector_index WHERE id='{identity}'),'rows',(SELECT json_agg(json_build_object('content',content,'dimension',vector_dims(embedding))) FROM baseline.chunk WHERE index_id='{identity}'));"))
        if actual['manifest']!=self.index['manifest']:raise ValueError('Stored index manifest differs')
        rows=actual['rows'] or []
        if sorted((r['content'] for r in rows),key=lambda c:c['id'])!=sorted(self.index['chunks'],key=lambda c:c['id']) or any(r['dimension']!=self.index['manifest']['dimension'] for r in rows):raise ValueError('Stored index chunks/dimensions differ')
    def search(self,query,day,limit=16):
        date.fromisoformat(day)
        if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=100:raise ValueError('Invalid retrieval limit')
        if vectors_valid([query],1)!=self.index['manifest']['dimension']:raise ValueError('Query dimension mismatch')
        identity=self.index['manifest']['index_id'];vector=vector_text(query)
        raw=self._sql(f"SELECT coalesce(json_agg(r),'[]'::json) FROM (SELECT id,embedding <=> '{vector}'::vector AS distance FROM baseline.chunk WHERE index_id='{identity}' AND covered_from<='{day}'::date AND '{day}'::date<covered_until ORDER BY distance,id LIMIT {limit}) r;")
        by_id={c['id']:c for c in self.index['chunks']}
        return [{**by_id[r['id']],'distance':r['distance']} for r in json.loads(raw)]
