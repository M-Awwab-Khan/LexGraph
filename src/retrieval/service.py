"""Replaceable query embeddings plus pure graph retrieval. No answer generation."""
from dataclasses import asdict
from .dates import resolve_date
from .expand import expand, RetrievalConfig, VERSION
from .index import EntrySearch


def failure(exc):
    status = getattr(exc,'code',None)
    if callable(status):
        try: status = status().name
        except Exception: status = None
    return {'exception_type':type(exc).__name__,'status':status if isinstance(status,(str,int)) else None}


class GraphRetriever:
    def __init__(self, snapshot, index, embedder, *, config=RetrievalConfig(), today=None):
        self.snapshot = snapshot; self.entry = EntrySearch(index,snapshot); self.embedder = embedder
        self.config = config; self.today = today
        expected = index.index['manifest']['embedding_config']
        if any(embedder.config.get(k) != expected.get(k) for k in ('provider','model','query_task','auto_truncate')):
            raise ValueError('Query/document embedding configuration differs')

    def retrieve(self, question, as_of=None):
        resolved = resolve_date(question,self.snapshot._instruments,as_of=as_of,today=self.today)
        common = {'version':VERSION,'date_resolution':resolved,'as_of':resolved['as_of'],
                  'assumed_date':resolved['assumed_date'],'config':asdict(self.config),'index':self.entry.config,
                  'graph_bundle_sha256':self.snapshot.bundle_sha256,'graph_snapshot_sha256':self.snapshot.sha256}
        if resolved['resolution'] == 'unsupported-today':
            return {**common,'status':'needs_clarification','reason':'Requested date cannot be resolved from sourced information', 'evidence_ids':[],'items':[],'seeds':[]}
        if not self.entry.covered(resolved['as_of']):
            return {**common,'status':'unknown','reason':'No reviewed evidence covers the resolved date', 'evidence_ids':[],'items':[],'seeds':[]}
        start = len(getattr(self.embedder,'events',[]))
        try:
            vector = self.embedder.query(question)
            return self.retrieve_vector(question,vector,as_of=as_of,date_resolution=resolved,embedding_events=getattr(self.embedder,'events',[])[start:])
        except Exception as exc:
            return {**common,'status':'error','error':failure(exc),'evidence_ids':[],'items':[],'seeds':[],
                    'embedding_events':getattr(self.embedder,'events',[])[start:]}

    def retrieve_vector(self, question, vector, *, as_of=None, date_resolution=None, embedding_events=None):
        resolved = resolve_date(question,self.snapshot._instruments,as_of=as_of,today=self.today)
        if date_resolution is not None and date_resolution != resolved: raise ValueError('Date resolution changed')
        if resolved['resolution'] == 'unsupported-today' or not self.entry.covered(resolved['as_of']):
            # This branch must not call the provider or rely on a supplied vector.
            return self.retrieve(question,as_of)
        ranked = self.entry.ranked(vector,resolved['as_of'])
        seeds = self.entry.seeds(ranked,self.config.entry_k)
        result = expand(self.snapshot,[s['version_id'] for s in seeds],resolved['as_of'],config=self.config)
        return {**result,'status':'ok' if result['evidence_ids'] else 'unknown','date_resolution':resolved,
                'assumed_date':resolved['assumed_date'],'index':self.entry.config,'seeds':seeds,
                'embedding_events':embedding_events or []}
