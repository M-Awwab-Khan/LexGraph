"""Provision-only entry ranking over unchanged, accepted document vectors."""
from src.baseline.index import validate_index, reference_search
from src.baseline.corpus import build_corpus


class EntrySearch:
    def __init__(self, store, snapshot):
        validate_index(store.index)
        self.store = store; self.index = store.index; self.snapshot = snapshot
        # Exact corpus equality ensures that hashes, dates, text and relation
        # qualifiers correspond to this graph; no gold information is used.
        bundle = {'bundle_sha256':snapshot.bundle_sha256,'nodes':list(snapshot._nodes.values()),
                  'versions':list(snapshot._versions.values()),'relations':list(snapshot._relations.values())}
        expected = build_corpus(bundle)
        if self.index['manifest']['corpus_sha256'] != expected['corpus_sha256'] or self.index['chunks'] != expected['chunks']:
            raise ValueError('Vector corpus differs from accepted graph')
        if len(self.index['chunks']) > 100: raise ValueError('Bounded entry search supports at most 100 chunks')
        self.config = {'index_id':self.index['manifest']['index_id'],'dimension':self.index['manifest']['dimension'],
                       'entry_filter':'reviewed provision versions only; exclude relation documents'}

    def covered(self, day):
        return any(v['verified'] and v['covered_from'] <= day < v['covered_until'] for v in self.snapshot._versions.values())

    def ranked(self, vector, day):
        return self.store.search(vector, day, max(1,len(self.index['chunks'])))

    def seeds(self, ranked, count):
        seen = set(); found = []
        for chunk in ranked:
            for identity in chunk['evidence_units']:
                if identity not in self.snapshot._versions or identity in seen: continue
                found.append({'version_id':identity,'chunk_id':chunk['id'],'distance':chunk['distance']}); seen.add(identity)
                if len(found) == count: return found
        return found


class ReferenceIndex:
    def __init__(self, index): self.index = index
    def search(self, vector, day, limit): return reference_search(self.index,vector,day,limit)
