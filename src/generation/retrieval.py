"""Answer adapters reuse frozen retrieval functions and exact stored vectors."""
from dataclasses import asdict
from src.retrieval.dates import resolve_date
from src.retrieval_v2.core import retrieve as directed, Config
from src.retrieval_v2.service import DirectedRetriever
from src.retrieval.expand import expand, RetrievalConfig
from src.retrieval.service import failure


class EvidenceRetriever:
    MODES = ('directed','routed_flat','plain_flat','graph_v1')

    def __init__(self, snapshot, store, embeddings, *, mode='directed', budget=16, selected=None, today=None):
        if mode not in self.MODES: raise ValueError('Unknown retrieval mode')
        self.snapshot=snapshot; self.store=store; self.embeddings=embeddings
        self.mode=mode; self.budget=budget; self.today=today
        self.settings=Config(evidence_budget=budget, **(selected or {}))
        # Validate accepted index/corpus/provider compatibility without a call.
        DirectedRetriever(snapshot,store,embeddings,config=self.settings,today=today)
        self.config={'mode':mode, **asdict(self.settings), 'index_id':store.index['manifest']['index_id'],
                     'embedding':embeddings.config}

    def retrieve(self, question, as_of=None):
        resolved=resolve_date(question,self.snapshot.instruments,as_of=as_of,today=self.today)
        day=resolved['as_of']
        common={'as_of':day,'date_resolution':resolved,'assumed_date':resolved['assumed_date'],
                'evidence_ids':[],'items':[]}
        if resolved['resolution']=='unsupported-today': return {**common,'status':'needs_clarification'}
        if not any(v.get('verified') and v.get('eval_eligible') and v['covered_from']<=day<v['covered_until'] for v in self.snapshot.versions.values()):
            return {**common,'status':'unknown'}
        if self.mode in ('directed','routed_flat'):
            preflight=directed(self.snapshot,[],question,day,config=self.settings,graph=self.mode=='directed')
            if preflight['requested_nodes'] and preflight['status']=='unknown': return {**preflight,**common,'status':'unknown'}
        start=len(getattr(self.embeddings,'events',[]))
        try:
            vector=self.embeddings.query(question)
            ranked=self.store.search(vector,day,len(self.store.index['chunks']))
            if self.mode in ('directed','routed_flat'):
                result=directed(self.snapshot,ranked,question,day,config=self.settings,graph=self.mode=='directed')
            elif self.mode=='graph_v1':
                seeds=[]
                for c in ranked:
                    identity=c['evidence_units'][0]
                    if identity in self.snapshot.versions and identity not in seeds: seeds.append(identity)
                    if len(seeds)==self.settings.entry_k: break
                result=expand(self.snapshot,seeds,day,config=RetrievalConfig(entry_k=self.settings.entry_k,max_hops=self.settings.max_hops,evidence_budget=self.budget,node_limit=self.settings.node_limit))
                result['status']='ok' if result['evidence_ids'] else 'unknown'
            else:
                ids=list(dict.fromkeys(c['evidence_units'][0] for c in ranked))[:self.budget]
                items=[]
                for identity in ids:
                    kind='version' if identity in self.snapshot.versions else 'relation'
                    row=(self.snapshot.versions if kind=='version' else self.snapshot.relations)[identity]
                    items.append({'id':identity,'kind':kind,kind:row,'citation_eligible':True})
                result={'status':'ok' if ids else 'unknown','evidence_ids':ids,'items':items,
                        'scope_note':'Only independently reviewed dated evidence; fragments do not certify complete Article wording or current legal force.'}
            return {**common,**result,'date_resolution':resolved,'assumed_date':resolved['assumed_date'],
                    'embedding_events':getattr(self.embeddings,'events',[])[start:]}
        except Exception as exc:
            return {**common,'status':'error','error':failure(exc),
                    'embedding_events':getattr(self.embeddings,'events',[])[start:]}
