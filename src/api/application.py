"""Injectable local API, lazy runtimes and a browser-safe response contract."""
from datetime import datetime, timezone
from threading import Lock
from src.graph import GraphAPI
from src.graph.store import canonical_day

COLLECTIONS={'fresh':'Reviewed edition excerpts','historical':'Reviewed historical subset'}


class BusyError(Exception):pass


def validate_request(data, *, question=False):
    allowed={'question','as_of','collection'} if question else {'node','as_of','collection'}
    if not isinstance(data,dict) or set(data)-allowed:raise ValueError('Unknown request fields')
    collection=data.get('collection','fresh')
    if not isinstance(collection,str) or collection not in COLLECTIONS:raise ValueError('Unknown collection')
    day=data.get('as_of')
    if day is not None:canonical_day(day)
    if question:
        text=data.get('question')
        if not isinstance(text,str) or not text.strip() or len(text)>4000:raise ValueError('Question must contain 1–4000 characters')
    return collection,day


def browser_answer(output):
    keys=('status','as_of','assumed_date','answer','claims','abstained','verification_status',
          'rejected_claims','verifier_flags','coverage_gaps','truncated')
    result={k:output.get(k) for k in keys}
    result['evidence']=output.get('supplied_context',[])
    result['date_warnings']=(output.get('date_resolution') or {}).get('warnings',[])
    result['scope_note']=(output.get('retrieval') or {}).get('scope_note')
    # Never expose raw provider responses, request prompts, credentials or SDK bodies.
    if output['status']=='error':result['message']='The answer could not be verified. Please retry.'
    return result


class Application:
    def __init__(self,loader=None,answer_factory=None):
        self.loader=loader or self._load;self.answer_factory=answer_factory or self._answer_factory
        self.panels={};self.services={};self.load_lock=Lock();self.answer_lock=Lock()

    @staticmethod
    def _load(collection):
        from eval.generation.inputs import panel_inputs
        return panel_inputs(collection)

    @staticmethod
    def _answer_factory(collection,panel):
        import json,os
        from pathlib import Path
        from dataclasses import fields
        from eval.generation.inputs import runtime,ROOT
        from src.baseline.provider import chat_model
        from src.generation.cache import CachedModel
        from src.generation.retrieval import EvidenceRetriever
        from src.generation.service import AnswerService
        from src.retrieval_v2.core import Config
        cache_only=os.environ.get('LEXGRAPH_CACHE_ONLY')=='1'
        store,embedding=runtime(panel,cache_only=cache_only)
        chosen=json.loads((ROOT/'eval/retrieval_v2/selected.json').read_text())['config']
        selected={k:v for k,v in chosen.items() if k in {f.name for f in fields(Config)} and k!='evidence_budget'}
        model=CachedModel(chat_model(),ROOT/'results/runs/web/model-cache',cache_only=cache_only)
        retriever=EvidenceRetriever(panel['snapshot'],store,embedding,mode='directed',selected=selected)
        return AnswerService(retriever,panel['snapshot'],model,model)

    def panel(self,collection):
        if not isinstance(collection,str) or collection not in COLLECTIONS:raise ValueError('Unknown collection')
        with self.load_lock:
            if collection not in self.panels:self.panels[collection]=self.loader(collection)
        return self.panels[collection]

    def catalog(self,collection='fresh'):
        snapshot=self.panel(collection)['snapshot'];nodes=snapshot.nodes;versions=snapshot.versions
        items=[]
        for identity in sorted({v['node_id'] for v in versions.values() if v['verified']}):
            node=nodes[identity]
            items.append({'id':identity,'label':node.get('title') or node.get('heading') or identity,
                          'coverage':[{'from':v['covered_from'],'until':v['covered_until'],'state':v['state']}
                                      for v in versions.values() if v['node_id']==identity and v['verified']]})
        return {'collection':collection,'title':COLLECTIONS[collection],'items':items,
                'snapshot_sha256':snapshot.sha256,'today':datetime.now(timezone.utc).date().isoformat()}

    def graph(self,method,data):
        collection,day=validate_request(data)
        node=data.get('node')
        if not isinstance(node,str) or not node:raise ValueError('Select a provision')
        api=GraphAPI(self.panel(collection)['snapshot'])
        if method=='article':return api.get_article(node,day)
        if method=='history':return api.amendment_history(node,day)
        raise ValueError('Unknown graph method')

    def answer(self,data):
        collection,day=validate_request(data,question=True)
        if not self.answer_lock.acquire(blocking=False):raise BusyError('An answer is already running')
        try:
            if collection not in self.services:self.services[collection]=self.answer_factory(collection,self.panel(collection))
            return browser_answer(self.services[collection].answer({'question':data['question'].strip(),'as_of':day,'evidence_budget':16}))
        finally:self.answer_lock.release()
