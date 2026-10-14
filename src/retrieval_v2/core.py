"""Pure explicit routing, requested graph links and disconnected vector fallback."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, asdict
import re
from src.graph.store import canonical_day
from src.graph.query import natural_key
from src.ingest.review import digest, normalized_json

VERSION = 'directed-retrieval-v2'
ARTICLE = r'[1-9]\d*[A-Z]*'
CLAUSE = r'(?:[1-9]\d*[A-Z]*|[a-z])'
TEXT_MENTION = re.compile(r'\bArticle\s+('+ARTICLE+r')(?:\s*(?:clause\s+('+CLAUSE+r')|\(\s*('+CLAUSE+r')\s*\)))?(?:\s+(proviso))?', re.I)
CANONICAL = re.compile(r'\barticle/('+ARTICLE+r')(?:/clause/('+CLAUSE+r')(?:/(proviso))?)?(?![\w/])', re.I)
REFERENCE_INTENT = re.compile(r'\b(?:refer\w*|cross[- ]references?|exempt\w*|linked|follow)\b', re.I)


@dataclass(frozen=True)
class Config:
    evidence_budget: int = 16
    reference_first: bool = True
    entry_k: int = 3
    max_hops: int = 2
    node_limit: int = 64

    def __post_init__(self):
        for name, low, high in [('evidence_budget',1,64),('entry_k',1,16),('max_hops',0,6),('node_limit',1,1024)]:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise ValueError('Invalid directed retrieval ' + name)
        if not isinstance(self.reference_first, bool): raise ValueError('Invalid reference priority')


def label(value):
    return value.upper() if value[0].isdigit() else value.lower()


def mentions(question):
    if not isinstance(question, str) or not question.strip() or len(question) > 10000:
        raise ValueError('Question must be nonempty and at most 10000 characters')
    matches = []
    for match in TEXT_MENTION.finditer(question):
        identity = 'article/' + match[1].upper(); clause = match[2] or match[3]
        if clause: identity += '/clause/' + label(clause)
        if match[4] and clause: identity += '/proviso'
        matches.append((match.start(), identity))
    for match in CANONICAL.finditer(question):
        identity = 'article/' + match[1].upper()
        if match[2]: identity += '/clause/' + label(match[2])
        if match[3]: identity += '/proviso'
        matches.append((match.start(), identity))
    identities = list(dict.fromkeys(i for _, i in sorted(matches)))
    if len(identities) > 16: raise ValueError('At most 16 explicit provision targets are supported')
    return identities


def retrieve(snapshot, ranked, question, day, *, config=Config(), graph=True):
    canonical_day(day); requested = mentions(question)
    if not isinstance(ranked, list) or len(ranked) > 10000: raise ValueError('Invalid bounded ranking')
    versions = snapshot._versions; relations = snapshot._relations; nodes = snapshot._nodes
    def valid(row):
        return bool(row and row.get('verified') and row.get('eval_eligible', row.get('kind') in ('REFERS_TO','EXEMPTS')) and row['covered_from'] <= day < row['covered_until'])
    order = {}; ranked_ids = []
    for chunk in ranked:
        if not isinstance(chunk.get('evidence_units'), list) or len(chunk['evidence_units']) != 1:
            raise ValueError('Ranking must identify one evidence unit per chunk')
        identity = chunk['evidence_units'][0]
        if not valid(versions.get(identity) or relations.get(identity)):
            raise ValueError('Unreviewed, foreign or wrong-date ranking')
        if identity not in order: order[identity] = len(order); ranked_ids.append(identity)
    def sort(ids): return sorted(ids, key=lambda i: (order.get(i,10001), natural_key(i)))
    by_node = {v['node_id']: v for v in versions.values() if valid(v)}
    def under(child, parent):
        while child in nodes:
            if child == parent: return True
            child = nodes[child].get('parent')
        return False
    def available(node):
        if node in by_node: return [by_node[node]['id']], 'independent version'
        if nodes.get(node,{}).get('kind') == 'Article':
            ids = [v['id'] for v in by_node.values() if under(v['node_id'],node)]
            if ids: return sort(ids), 'independently reviewed descendants; whole Article not certified'
        return [], 'no independent reviewed wording at as_of'
    reference_intent = bool(REFERENCE_INTENT.search(question))
    selected = {}; reasons = {}; omitted = []; gaps = []; resolved = []; scoped_parents = []
    specific = [n for n in requested if '/clause/' in n]
    for node in requested:
        # A bare Article mention accompanying a more specific clause identifies
        # its parent as context. Make this routing interpretation visible.
        if '/clause/' not in node and any(under(child,node) for child in specific):
            scoped_parents.append(node); continue
        ids, note = available(node)
        resolved.extend(ids)
        if note != 'independent version': gaps.append({'node_id':node,'reason':note,'available_version_ids':ids})
    resolved = list(dict.fromkeys(resolved))
    def package(ids, reason, close=True):
        ids = list(dict.fromkeys(ids))
        if close:
            for identity in list(ids):
                r = relations.get(identity)
                if r:
                    ids.extend([r['version_id']])
                    if r['scope'].get('evidence_version_id'): ids.append(r['scope']['evidence_version_id'])
        ids = list(dict.fromkeys(ids))
        if any(not valid(versions.get(i) or relations.get(i)) for i in ids):
            raise ValueError('Invalid relation support or evidence package')
        fresh = [i for i in ids if i not in selected]
        if len(selected) + len(fresh) > config.evidence_budget:
            omitted.append({'evidence_ids':ids,'reason':reason,'cause':'evidence-budget'}); return
        for identity in ids:
            selected.setdefault(identity,versions.get(identity) or relations.get(identity))
            if reason not in reasons.setdefault(identity,[]): reasons[identity].append(reason)
    for identity in resolved: package([identity], {'via':'explicit-query-target'})
    seeds = [i for i in ranked_ids if i in versions][:config.entry_k]
    visited = set(); limit_reached = False
    def follow():
        nonlocal limit_reached
        starting = list(dict.fromkeys(requested + [versions[i]['node_id'] for i in resolved])) if requested else [versions[i]['node_id'] for i in seeds]
        queue = deque((n,0) for n in starting)
        while queue:
            node, depth = queue.popleft()
            if node in visited: continue
            if len(visited) >= config.node_limit: limit_reached=True; break
            visited.add(node)
            if depth >= config.max_hops: continue
            incident = [r for r in relations.values() if valid(r) and (under(r['from_node'],node) or under(r['to_node'],node))]
            for r in sorted(incident,key=lambda r:(r['kind'],natural_key(r['from_node']),natural_key(r['to_node']),r['id'])):
                package([r['id']], {'via':r['kind'],'relation_id':r['id'],'hops':depth+1})
                other = r['to_node'] if under(r['from_node'],node) else r['from_node']
                targets, _ = available(other)
                for identity in targets: package([identity], {'via':'reviewed-reference-target','relation_id':r['id'],'hops':depth+1})
                queue.append((other,depth+1))
    # A specific unsupported wording request must not be replaced with unrelated
    # corpus evidence. Reference/exemption questions can still have reviewed edges.
    linked_coverage = reference_intent and any(valid(r) and any(under(r['from_node'],n) or under(r['to_node'],n) for n in requested) for r in relations.values())
    unsupported = bool(requested and not resolved and not linked_coverage)
    if not unsupported:
        if graph and reference_intent and config.reference_first: follow()
        for identity in ranked_ids:
            package([identity], {'via':'vector-fallback','rank':order[identity]+1}, close=graph)
        if graph and reference_intent and not config.reference_first: follow()
    items = []
    for identity,row in selected.items():
        if identity in versions:
            items.append({'id':identity,'kind':'version','version':row,'citation_eligible':True,'reasons':reasons[identity]})
        else:
            support = list(dict.fromkeys([row['version_id'], row['scope'].get('evidence_version_id',row['version_id'])]))
            if graph and not set(support) <= set(selected): raise ValueError('Unclosed graph relation')
            items.append({'id':identity,'kind':'relation','relation':row,'supporting_version_ids':support,'citation_eligible':True,'reasons':reasons[identity]})
    result = {'version':VERSION,'as_of':day,'config':asdict(config),'mode':'hybrid' if graph else 'routed-flat',
              'status':'ok' if selected else 'unknown','evidence_ids':list(selected),'items':items,
              'requested_nodes':requested,'requested_version_ids':resolved,'scoped_parent_mentions':scoped_parents,
              'coverage_gaps':gaps,'explicit_coverage_complete':not gaps,
              'reference_intent':reference_intent,'seed_version_ids':seeds,
              'graph_visited_nodes':len(visited),'node_limit_reached':limit_reached,
              'omitted_packages':omitted,'truncated':bool(omitted or limit_reached),
              'graph_bundle_sha256':snapshot.bundle_sha256,'graph_snapshot_sha256':snapshot.sha256,
              'scope_note':'Only independently reviewed dated evidence. Parent/target identities and partial Article fragments do not certify whole wording or operational legal force.'}
    result['logical_sha256'] = digest(normalized_json(result))
    return deepcopy(result)
