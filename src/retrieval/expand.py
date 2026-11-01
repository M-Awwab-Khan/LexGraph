"""Bounded deterministic graph expansion and atomic reviewed evidence selection."""
from collections import deque
from copy import deepcopy
from dataclasses import asdict, dataclass
from src.graph.query import GraphAPI, natural_key, STRUCTURE_NOTE
from src.graph.store import canonical_day
from src.ingest.review import digest, normalized_json

VERSION = 'graph-retrieval-v1'


@dataclass(frozen=True)
class RetrievalConfig:
    entry_k: int = 3
    max_hops: int = 2
    evidence_budget: int = 16
    node_limit: int = 64

    def __post_init__(self):
        for name, lower, upper in [('entry_k',1,16), ('max_hops',0,6), ('evidence_budget',1,64), ('node_limit',1,1024)]:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not lower <= value <= upper:
                raise ValueError('Invalid retrieval ' + name)
        if self.entry_k > self.evidence_budget or self.entry_k > self.node_limit:
            raise ValueError('Seed count exceeds evidence/node budget')


def expand(snapshot, seeds, day, *, config=RetrievalConfig()):
    canonical_day(day)
    if not isinstance(seeds, list) or any(not isinstance(i,str) for i in seeds) or len(seeds) > config.entry_k or len(seeds) != len(set(seeds)):
        raise ValueError('Invalid entry seeds')
    api = GraphAPI(snapshot)
    versions = snapshot._versions; relations = snapshot._relations
    def valid(v): return v.get('verified') and v.get('eval_eligible', v.get('kind') in ('EXEMPTS','REFERS_TO')) and v['covered_from'] <= day < v['covered_until']
    for identity in seeds:
        if identity not in versions or not valid(versions[identity]): raise ValueError('Unreviewed or wrong-date seed')
    selected = {}; reasons = {}; omitted = []; gaps = []; structural = {}
    def package(ids, reason):
        ids = list(dict.fromkeys(ids))
        for identity in ids:
            row = versions.get(identity) or relations.get(identity)
            if not row or not valid(row): raise ValueError('Expansion encountered invalid dated evidence')
        fresh = [i for i in ids if i not in selected]
        if len(selected) + len(fresh) > config.evidence_budget:
            omitted.append({'evidence_ids': ids, 'reason': reason, 'cause': 'evidence-budget'}); return
        for identity in ids:
            selected.setdefault(identity, versions.get(identity) or relations.get(identity))
            if reason not in reasons.setdefault(identity, []): reasons[identity].append(reason)
    queue = deque(); visited = {}
    for seed in seeds:
        node = versions[seed]['node_id']; package([seed], {'via': 'vector-entry', 'seed_version_id': seed})
        if node not in visited: visited[node] = 0; queue.append((node,0,[node]))
    node_truncated = False
    while queue:
        node, depth, path = queue.popleft()
        structural[node] = {'node': snapshot._nodes[node], 'citation_eligible': False, 'structure_note': STRUCTURE_NOTE}
        current = api._selected(node, day)
        if current: package([current['id']], {'via': 'node-version', 'path': path, 'hops': depth})
        else: gaps.append({'node_id': node, 'reason': 'No independent reviewed version at as_of'})
        if depth >= config.max_hops: continue
        transitions = []
        incident = sorted((r for r in relations.values() if node in (r['from_node'],r['to_node']) and valid(r)), key=lambda r:(r['kind'],natural_key(r['from_node']),natural_key(r['to_node']),r['id']))
        for relation in incident:
            other = relation['to_node'] if node == relation['from_node'] else relation['from_node']
            units = [relation['id'], relation['version_id']]
            if relation['scope'].get('evidence_version_id'): units.append(relation['scope']['evidence_version_id'])
            package(units, {'via': relation['kind'], 'relation_id': relation['id'], 'path': path + [other], 'hops': depth+1,
                            'navigation_direction': 'forward' if node == relation['from_node'] else 'reverse; legal relation direction unchanged'})
            transitions.append(other)
        parent = snapshot._nodes[node].get('parent')
        if parent: transitions.append(parent)
        transitions.extend(api._children.get(node, []))
        for other in dict.fromkeys(transitions):
            if other in visited: continue
            if len(visited) >= config.node_limit:
                node_truncated = True; continue
            visited[other] = depth + 1; queue.append((other,depth+1,path+[other]))
    items = []
    amendments = []
    for identity, row in selected.items():
        if identity in versions:
            items.append({'id': identity, 'kind': 'version', 'version': row, 'citation_eligible': True, 'reasons': reasons[identity]})
            event = api._events[identity]; instrument = snapshot._instruments.get(event['instrument'])
            operations = [{'id':o['id'],'target_nodes':o['target_nodes'],'section':o['section'],'sources':o['sources'],
                           'amending_text_sha256':digest(o['amending_text']),'amending_text_verified':False}
                          for o in snapshot._operations.values() if event['kind']=='amendment' and o['instrument']==event['instrument'] and row['node_id'] in o['target_nodes']]
            amendments.append({'version_id':identity,'event':event,'instrument':instrument,'operations':operations,'citation_eligible':False})
        else:
            units = [row['version_id']]
            if row['scope'].get('evidence_version_id'): units.append(row['scope']['evidence_version_id'])
            if not set(units) <= set(selected): raise ValueError('Unclosed relation evidence')
            items.append({'id':identity,'kind':'relation','relation':row,'supporting_version_ids':sorted(set(units)),'citation_eligible':True,'reasons':reasons[identity]})
    result = {'version':VERSION,'as_of':day,'config':asdict(config),'graph_bundle_sha256':snapshot.bundle_sha256,
              'graph_snapshot_sha256':snapshot.sha256,'seed_version_ids':seeds,'evidence_ids':list(selected),'items':items,
              'structural_context':list(structural.values()),'amendment_context':amendments,'unknown_nodes':gaps,
              'truncated':bool(omitted or node_truncated),'omitted_packages':omitted,'node_limit_reached':node_truncated,
              'visited_nodes':len(visited),'scope_note':'Bounded reviewed amended-text evidence; unversioned structure and incomplete corpus do not certify full legal coverage.'}
    result['logical_sha256'] = digest(normalized_json(result))
    return deepcopy(result)
