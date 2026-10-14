"""Replaceable date-aware vector interface around the pure directed retriever."""
from src.baseline.corpus import build_corpus
from src.baseline.index import validate_index
from src.retrieval.dates import resolve_date
from src.retrieval.service import failure
from .core import Config, retrieve


class DirectedRetriever:
    def __init__(self, snapshot, store, embedder, *, config=Config(), today=None):
        self.snapshot=snapshot;self.store=store;self.embedder=embedder;self.config=config;self.today=today
        validate_index(store.index)
        bundle={'bundle_sha256':snapshot.bundle_sha256,'nodes':list(snapshot.nodes.values()),
                'versions':list(snapshot.versions.values()),'relations':list(snapshot.relations.values())}
        corpus=build_corpus(bundle)
        if corpus['corpus_sha256']!=store.index['manifest']['corpus_sha256'] or corpus['chunks']!=store.index['chunks']:
            raise ValueError('Directed vector corpus differs from reviewed graph')
        expected=store.index['manifest']['embedding_config']
        if any(embedder.config.get(k)!=expected.get(k) for k in ('provider','model','query_task','auto_truncate')):
            raise ValueError('Directed query/document embedding configuration differs')

    def _preflight(self,question,as_of):
        resolved=resolve_date(question,self.snapshot.instruments,as_of=as_of,today=self.today)
        day=resolved['as_of']
        result=retrieve(self.snapshot,[],question,day,config=self.config)
        covered=any(v.get('verified') and v['covered_from']<=day<v['covered_until'] for v in self.snapshot.versions.values())
        blocked=resolved['resolution']=='unsupported-today' or not covered or (result['requested_nodes'] and result['status']=='unknown')
        if blocked:
            result.update(status='needs_clarification' if resolved['resolution']=='unsupported-today' else 'unknown',evidence_ids=[],items=[])
        return resolved,result,blocked

    def retrieve(self,question,as_of=None):
        resolved,result,blocked=self._preflight(question,as_of)
        if blocked:return {**result,'date_resolution':resolved,'assumed_date':resolved['assumed_date'],'embedding_events':[]}
        start=len(getattr(self.embedder,'events',[]))
        try:
            vector=self.embedder.query(question)
            out=self.retrieve_vector(question,vector,as_of=as_of)
            out['embedding_events']=getattr(self.embedder,'events',[])[start:]
            return out
        except Exception as exc:
            return {'version':'directed-retrieval-v2','status':'error','as_of':resolved['as_of'],
                    'date_resolution':resolved,'error':failure(exc),'evidence_ids':[],'items':[],
                    'embedding_events':getattr(self.embedder,'events',[])[start:]}

    def retrieve_vector(self,question,vector,*,as_of=None):
        resolved,result,blocked=self._preflight(question,as_of)
        if not blocked:
            ranked=self.store.search(vector,resolved['as_of'],max(1,len(self.store.index['chunks'])))
            result=retrieve(self.snapshot,ranked,question,resolved['as_of'],config=self.config)
        return {**result,'date_resolution':resolved,'assumed_date':resolved['assumed_date']}
