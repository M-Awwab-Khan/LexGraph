"""Pure dated graph queries. No model, embedding or network dependency."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from datetime import datetime, timezone
import re

from .store import canonical_day

VERSION = '004.1'
STRUCTURE_NOTE = 'Unversioned reconciled inventory; node presence does not certify existence at as_of.'
RELATION_NOTE = 'Only stored reviewed relation scope; empty results do not certify absence of all constitutional relations.'


def natural_key(identity):
    return tuple((0, int(piece)) if piece.isdigit() else (1, piece) for piece in re.split(r'(\d+)', identity))


def node_identity(value):
    if isinstance(value, bool):
        raise ValueError('Invalid node identity')
    if isinstance(value, int):
        if value < 1: raise ValueError('Article number must be positive')
        return 'article/' + str(value)
    if not isinstance(value, str) or not value or len(value) > 512:
        raise ValueError('Invalid node identity')
    if re.fullmatch(r'[1-9]\d*[A-Z]*', value):
        return 'article/' + value
    if not re.fullmatch(r'[A-Za-z0-9_.:-]+(?:/[A-Za-z0-9_.:-]+)*', value):
        raise ValueError('Use a canonical graph node ID')
    return value


class GraphAPI:
    def __init__(self, snapshot, *, today=None):
        self._snapshot = snapshot
        self._today = today or (lambda: datetime.now(timezone.utc).date().isoformat())
        self._children = {}
        self._versions = {}
        self._events = {e['version_id']: e for e in snapshot._events.values()}
        for n in snapshot._nodes.values():
            self._children.setdefault(n.get('parent'), []).append(n['id'])
        for children in self._children.values(): children.sort(key=natural_key)
        for v in snapshot._versions.values():
            if v['verified']: self._versions.setdefault(v['node_id'], []).append(v)
        for rows in self._versions.values(): rows.sort(key=lambda v: (v['covered_from'], v['id']))

    def _base(self, method, identity, as_of):
        identity = node_identity(identity)
        day = canonical_day(self._today() if as_of is None else as_of)
        return {'api_version': VERSION, 'query': method, 'node_id': identity,
                'as_of': day, 'assumed_date': as_of is None,
                'graph_bundle_sha256': self._snapshot.bundle_sha256,
                'graph_snapshot_sha256': self._snapshot.sha256,
                'timeline_kind': 'reviewed amended text; operational legal force not certified',
                'status': 'ok' if identity in self._snapshot._nodes else 'not_found'}

    def _selected(self, identity, day):
        matches = [v for v in self._versions.get(identity, []) if v['covered_from'] <= day < v['covered_until']]
        if len(matches) > 1: raise ValueError('Ambiguous reviewed version')
        return matches[0] if matches else None

    def _coverage(self, identity):
        return [{'version_id': v['id'], 'state': v['state'], 'covered_from': v['covered_from'],
                 'covered_until': v['covered_until'], 'review_id': v['review_id']}
                for v in self._versions.get(identity, [])]

    def _state(self, identity, day):
        v = self._selected(identity, day)
        return {'node': self._snapshot._nodes[identity], 'status': v['state'] if v else 'unknown',
                'version': v, 'available_coverage': self._coverage(identity), 'structure_note': STRUCTURE_NOTE}

    def _scope(self, identity, include_descendants):
        if not isinstance(include_descendants, bool): raise ValueError('include_descendants must be boolean')
        result = [identity]
        if include_descendants:
            queue = deque(self._children.get(identity, []))
            while queue:
                current = queue.popleft()
                result.append(current)
                queue.extend(self._children.get(current, []))
        return result

    def get_article(self, identity, as_of=None):
        """Return one independent Article/Clause/ScheduleEntry version, never assemble a parent."""
        result = self._base('get_article', identity, as_of)
        if result['status'] == 'not_found':
            return {**result, 'version': None, 'available_coverage': []}
        node = self._snapshot._nodes[result['node_id']]
        if node['kind'] not in ('Article', 'Clause', 'ScheduleEntry'):
            raise ValueError('get_article requires an Article, Clause or ScheduleEntry')
        result.update(self._state(result['node_id'], result['as_of']))
        if result['status'] == 'unknown': result['reason'] = 'No independently reviewed version covers the requested date.'
        return deepcopy(result)

    def amendment_history(self, identity, as_of=None, *, include_descendants=True):
        """Stored reviewed chronology; future events are annotated, not suppressed."""
        result = self._base('amendment_history', identity, as_of)
        result['items'] = []
        result['history_scope'] = 'Complete stored reviewed chronology; not an as-known-at-time reconstruction.'
        scope = self._scope(result['node_id'], include_descendants)
        if result['status'] == 'not_found': return result
        versions = [v for node in scope for v in self._versions.get(node, [])]
        for v in sorted(versions, key=lambda x: (x['covered_from'], natural_key(x['node_id']), x['id'])):
            event = self._events[v['id']]
            instrument = self._snapshot._instruments.get(event['instrument'])
            operations = []
            if event['kind'] == 'amendment':
                for op in self._snapshot._operations.values():
                    if op['instrument'] == event['instrument'] and v['node_id'] in op['target_nodes']:
                        # Amending passages are source transcriptions, not separately
                        # human-approved legal wording. Expose locators/hash only.
                        operations.append({k: op[k] for k in ('id', 'instrument', 'section', 'target_nodes', 'effective_on', 'sources')})
                        operations[-1].update({'amending_text_sha256': sha256(op['amending_text'].encode()).hexdigest(),
                                               'amending_text_verified': False,
                                               'representation': op.get('representation', 'source transcription')})
            result['items'].append({'version': v, 'event': event, 'instrument': instrument,
                                    'operations': sorted(operations, key=lambda o: natural_key(o['id'])),
                                    'relative_to_as_of': 'future' if v['covered_from'] > result['as_of'] else 'current' if result['as_of'] < v['covered_until'] else 'past'})
        result['status'] = 'ok' if versions else 'unknown'
        result['scope_nodes'] = scope
        result['structure_note'] = STRUCTURE_NOTE
        return deepcopy(result)

    def _relations(self, method, identity, as_of, include_descendants=False):
        result = self._base(method, identity, as_of)
        result.update({'items': [], 'scope_note': RELATION_NOTE, 'reviewed_scope_nodes': [], 'coverage_status': 'unknown'})
        scope = set(self._scope(result['node_id'], include_descendants))
        if result['status'] == 'not_found': return result
        kind = 'REFERS_TO' if method == 'cross_refs' else 'EXEMPTS'
        related = [r for r in self._snapshot._relations.values() if r['kind'] == kind and
                   (r['from_node'] in scope if kind == 'REFERS_TO' else r['to_node'] == result['node_id'])]
        known_sources = sorted({r['from_node'] for r in related}, key=natural_key)
        covered = [n for n in known_sources if self._selected(n, result['as_of'])]
        result['reviewed_scope_nodes'] = known_sources
        result['coverage_status'] = 'covered' if known_sources and len(covered) == len(known_sources) else 'partial' if covered else 'unknown'
        result['status'] = 'ok' if result['coverage_status'] == 'covered' else result['coverage_status']
        for r in sorted(related, key=lambda r: (natural_key(r['from_node']), natural_key(r['to_node']), r['id'])):
            if not r['covered_from'] <= result['as_of'] < r['covered_until']: continue
            ids = {r['version_id']}
            if r['scope'].get('evidence_version_id'): ids.add(r['scope']['evidence_version_id'])
            result['items'].append({'relation': r, 'evidence_versions': [self._snapshot._versions[i] for i in sorted(ids)],
                                    'target': {'node': self._snapshot._nodes[r['to_node']],
                                               'reviewed_text_status': self._state(r['to_node'], result['as_of'])['status']}})
        return deepcopy(result)

    def cross_refs(self, identity, as_of=None, *, include_descendants=True):
        """Outgoing stored REFERS_TO; preserve actual originating clause IDs."""
        return self._relations('cross_refs', identity, as_of, include_descendants)

    def exemptions(self, identity, as_of=None):
        """Incoming qualified EXEMPTS; does not certify Article 8's own wording."""
        identity = node_identity(identity)
        node = self._snapshot._nodes.get(identity)
        if node and node['kind'] != 'Article': raise ValueError('exemptions requires an Article ID')
        return self._relations('exemptions', identity, as_of)

    def children(self, identity, as_of=None, *, recursive=False, max_depth=8):
        result = self._base('children', identity, as_of)
        if not isinstance(recursive, bool): raise ValueError('recursive must be boolean')
        if not isinstance(max_depth, int) or isinstance(max_depth, bool) or not 1 <= max_depth <= 32:
            raise ValueError('max_depth must be an integer from 1 to 32')
        result.update({'items': [], 'structure_note': STRUCTURE_NOTE, 'truncated': False})
        if result['status'] == 'not_found': return result
        queue = deque((n, 1) for n in self._children.get(result['node_id'], []))
        while queue:
            node, depth = queue.popleft()
            result['items'].append({**self._state(node, result['as_of']), 'depth': depth})
            children = self._children.get(node, [])
            if recursive and depth < max_depth: queue.extend((n, depth + 1) for n in children)
            elif recursive and children: result['truncated'] = True
        return deepcopy(result)
