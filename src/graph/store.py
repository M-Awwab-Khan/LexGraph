"""Validated immutable graph snapshots; existing Postgres tables are read-only."""
import base64
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re

from src.ingest.load import psql
from src.ingest.review import digest, normalized_json

ROOT = Path(__file__).resolve().parents[2]
COLLECTIONS = ('nodes', 'versions', 'relations', 'operations', 'instruments', 'change_events')


def canonical_day(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Date must use YYYY-MM-DD')
    date.fromisoformat(value)
    return value


def stable_data(data):
    result = deepcopy(data)
    for name in COLLECTIONS:
        result[name] = sorted(result[name], key=lambda x: x['id'])
    result['sources'] = sorted(result['sources'], key=lambda x: (x['sha256'], x['requested_url']))
    result['amends'] = sorted(result['amends'], key=lambda x: (x['operation_id'], x['target_node']))
    return result


def bundle_data(bundle):
    return stable_data({
        'bundle_sha256': bundle['bundle_sha256'], 'review': bundle['review'],
        **{key: bundle[key] for key in COLLECTIONS},
        'sources': list({(s['sha256'], s['requested_url']): {k: s[k] for k in ('sha256', 'requested_url', 'size_bytes')} for s in bundle['sources']}.values()),
        'amends': [{'operation_id': o['id'], 'target_node': target,
                    'instrument_id': o['instrument'], 'effective_on': o['effective_on']}
                   for o in bundle['operations'] for target in o['target_nodes']],
    })


class GraphSnapshot:
    """A checked point-in-time store snapshot. Construct a new one to refresh."""
    def __init__(self, data, *, expected_sha256=None):
        self._data = stable_data(data)
        self.sha256 = digest(normalized_json(self._data))
        if expected_sha256 is not None and self.sha256 != expected_sha256:
            raise ValueError('Stored graph differs from accepted snapshot')
        self.bundle_sha256 = self._data['bundle_sha256']
        self._nodes = self._index('nodes')
        self._versions = self._index('versions')
        self._relations = self._index('relations')
        self._operations = self._index('operations')
        self._instruments = self._index('instruments')
        self._events = self._index('change_events')
        self._validate()

    @property
    def nodes(self): return deepcopy(self._nodes)

    @property
    def versions(self): return deepcopy(self._versions)

    @property
    def relations(self): return deepcopy(self._relations)

    @property
    def operations(self): return deepcopy(self._operations)

    @property
    def instruments(self): return deepcopy(self._instruments)

    @property
    def events(self): return deepcopy(self._events)

    def _index(self, name):
        rows = self._data[name]
        indexed = {r['id']: r for r in rows}
        if len(indexed) != len(rows):
            raise ValueError('Duplicate ' + name + ' identity')
        return indexed

    @classmethod
    def from_bundle(cls, bundle, *, expected_bundle_sha256=None):
        unsigned = {k: v for k, v in bundle.items() if k != 'bundle_sha256'}
        if digest(normalized_json(unsigned)) != bundle['bundle_sha256']:
            raise ValueError('Bundle hash mismatch')
        if expected_bundle_sha256 is not None and bundle['bundle_sha256'] != expected_bundle_sha256:
            raise ValueError('Bundle differs from accepted ingestion')
        return cls(bundle_data(bundle))

    @classmethod
    def accepted(cls, root=ROOT):
        acceptance = json.loads((root / 'docs/ingestion-acceptance.json').read_text())
        bundle = json.loads((root / 'data/processed/ingest/bundle.json').read_text())
        return cls.from_bundle(bundle, expected_bundle_sha256=acceptance['bundle_sha256'])

    def _validate(self):
        review = self._data['review']
        if not review.get('review_id') or not review.get('reviewer') or not review.get('recorded_at'):
            raise ValueError('Missing human review')
        acquisitions = {(s['sha256'], s['requested_url']) for s in self._data['sources']}
        if any(not re.fullmatch(r'[0-9a-f]{64}', s['sha256']) or s['size_bytes'] <= 0 for s in self._data['sources']):
            raise ValueError('Invalid source identity')
        for name in COLLECTIONS:
            for row in self._data[name]:
                if not row.get('sources') or any((s['snapshot_sha256'], s['url']) not in acquisitions or not s.get('locator') for s in row['sources']):
                    raise ValueError('Missing or mismatched provenance')
        for node in self._nodes.values():
            if node['kind'] == 'CaseLaw':
                raise ValueError('Case law is out of scope')
            seen = {node['id']}
            parent = node.get('parent')
            while parent:
                if parent not in self._nodes:
                    raise ValueError('Dangling hierarchy parent')
                if parent in seen:
                    raise ValueError('Hierarchy cycle')
                seen.add(parent)
                parent = self._nodes[parent].get('parent')
        grouped = {}
        for v in self._versions.values():
            if v['node_id'] not in self._nodes or digest(v['text']) != v['text_sha256']:
                raise ValueError('Invalid version endpoint or text hash')
            if v['verified']:
                if v['tier'] not in ('A', 'B') or v['review_id'] != review['review_id'] or not v['eval_eligible']:
                    raise ValueError('Unreviewed version promotion')
                canonical_day(v['covered_from']); canonical_day(v['covered_until'])
                if v['covered_from'] >= v['covered_until'] or v['state'] not in ('present', 'absent'):
                    raise ValueError('Invalid reviewed coverage/state')
                if v['state'] == 'absent' and v['text']:
                    raise ValueError('Absent state has operative text')
                if v['state'] == 'present' and not v['text'].strip():
                    raise ValueError('Present state lacks text')
                grouped.setdefault(v['node_id'], []).append(v)
            elif v['eval_eligible'] or v['review_id'] or v['covered_from'] or v['covered_until']:
                raise ValueError('Unreviewed temporal evidence')
            seen = {v['id']}; prior = v.get('supersedes')
            while prior:
                if prior not in self._versions or self._versions[prior]['node_id'] != v['node_id']:
                    raise ValueError('Dangling or foreign predecessor')
                if prior in seen:
                    raise ValueError('Version predecessor cycle')
                seen.add(prior); prior = self._versions[prior].get('supersedes')
        for rows in grouped.values():
            rows.sort(key=lambda v: (v['covered_from'], v['id']))
            if rows[0].get('supersedes') is not None:
                raise ValueError('Earliest reviewed version has predecessor')
            for previous, current in zip(rows, rows[1:]):
                if previous['covered_until'] > current['covered_from']:
                    raise ValueError('Overlapping reviewed coverage')
                if current.get('supersedes') != previous['id']:
                    raise ValueError('Missing chronological predecessor')
        for instrument in self._instruments.values():
            if instrument['kind'] != 'enacted-amendment' or instrument['review_id'] != review['review_id']:
                raise ValueError('Unreviewed instrument')
            canonical_day(instrument['effective_on']); canonical_day(instrument['assent_on'])
            for field in ('published_on', 'sunset_exclusive'):
                if instrument.get(field): canonical_day(instrument[field])
            if instrument.get('sunset_exclusive') and instrument['sunset_exclusive'] <= instrument['effective_on']:
                raise ValueError('Invalid instrument sunset')
        for op in self._operations.values():
            instrument = self._instruments.get(op['instrument'])
            if not instrument or op['effective_on'] != instrument['effective_on'] or not op['amending_text']:
                raise ValueError('Undated or unsourced operation')
            if any(n not in self._nodes for n in op['target_nodes']):
                raise ValueError('Dangling operation target')
        expected_links = {(o['id'], t, o['instrument'], o['effective_on']) for o in self._operations.values() for t in o['target_nodes']}
        links = [(r['operation_id'], r['target_node'], r['instrument_id'], r['effective_on']) for r in self._data['amends']]
        if len(links) != len(set(links)) or set(links) != expected_links:
            raise ValueError('AMENDS links differ from dated operations')
        events_by_version = {e['version_id']: e for e in self._events.values()}
        if len(events_by_version) != len(self._events) or set(events_by_version) != {v['id'] for v in self._versions.values() if v['verified']}:
            raise ValueError('Incomplete reviewed change events')
        for vid, event in events_by_version.items():
            v = self._versions[vid]
            if event['on'] != v['covered_from'] or event['review_id'] != v['review_id']:
                raise ValueError('Change boundary/review mismatch')
            if event['kind'] == 'coverage-baseline':
                if event['instrument'] is not None or v.get('supersedes'):
                    raise ValueError('Invalid coverage baseline')
            else:
                field = {'amendment': 'effective_on', 'expiry': 'sunset_exclusive'}.get(event['kind'])
                instrument = self._instruments.get(event['instrument'])
                if not field or not instrument or event['on'] != instrument[field]:
                    raise ValueError('Unsourced change boundary')
        for r in self._relations.values():
            v = self._versions.get(r['version_id'])
            if r['kind'] not in ('EXEMPTS', 'REFERS_TO') or r['from_node'] not in self._nodes or r['to_node'] not in self._nodes:
                raise ValueError('Invalid relation endpoint/kind')
            if not r['verified'] or not v or not v['verified'] or v['state'] != 'present' or r['review_id'] != v['review_id'] or r['tier'] != v['tier']:
                raise ValueError('Unreviewed relation evidence')
            if (r['covered_from'], r['covered_until']) != (v['covered_from'], v['covered_until']):
                raise ValueError('Relation coverage mismatch')
            if r['kind'] == 'EXEMPTS':
                if v['node_id'] != r['from_node'] or r['to_node'] != 'article/8' or r['scope'].get('target_clauses') != ['1', '2'] or r['scope'].get('is_general_constitutionality_reasoning') is not False:
                    raise ValueError('Exemption scope mismatch')
            else:
                evidence = self._versions.get(r['scope'].get('evidence_version_id'))
                if not evidence or not evidence['verified'] or evidence['state'] != 'present' or evidence['node_id'] != r['from_node'] or (evidence['covered_from'], evidence['covered_until']) != (r['covered_from'], r['covered_until']):
                    raise ValueError('Cross-reference controlling evidence mismatch')


# Physical columns override redundant JSON attributes. Consistency checks also
# validate provenance/link/review rows before comparing accepted snapshot hashes.
EXPORT_SQL = """
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT jsonb_build_object(
 'bundle_sha256', %(hash)s,
 'review', (SELECT h.approval_document FROM lexgraph.human_review h JOIN lexgraph.ingestion_run i ON h.id=i.manifest->'review'->>'review_id' WHERE i.bundle_sha256=%(hash)s),
 'nodes', (SELECT coalesce(jsonb_agg(attributes || jsonb_build_object('id',id,'kind',kind,'label',label,'parent',parent_id)), '[]') FROM lexgraph.node),
 'versions', (SELECT coalesce(jsonb_agg(details || jsonb_build_object('id',id,'node_id',node_id,'text',text_content,'text_sha256',text_sha256,'tier',tier,'state',state,'representation',representation,'verified',verified,'eval_eligible',eval_eligible,'review_id',review_id,'covered_from',covered_from,'covered_until',covered_until,'supersedes',supersedes_id)), '[]') FROM lexgraph.text_version),
 'relations', (SELECT coalesce(jsonb_agg(to_jsonb(r)), '[]') FROM lexgraph.temporal_relation r),
 'operations', (SELECT coalesce(jsonb_agg(attributes || jsonb_build_object('id',id,'instrument',instrument,'section',section,'amending_text',amending_text)), '[]') FROM lexgraph.amendment_operation),
 'instruments', (SELECT coalesce(jsonb_agg(attributes || jsonb_build_object('id',id,'kind',kind,'assent_on',assent_on,'effective_on',effective_on,'published_on',published_on,'sunset_exclusive',sunset_exclusive,'review_id',review_id)), '[]') FROM lexgraph.amendment_instrument),
 'change_events', (SELECT coalesce(jsonb_agg(attributes || jsonb_build_object('id',id,'version_id',version_id,'on',boundary_on,'kind',kind,'instrument',instrument_id,'review_id',review_id)), '[]') FROM lexgraph.change_event),
 'amends', (SELECT coalesce(jsonb_agg(to_jsonb(a)), '[]') FROM lexgraph.amends a),
 'sources', (SELECT coalesce(jsonb_agg(to_jsonb(a)), '[]') FROM (SELECT DISTINCT s.sha256,s.size_bytes,a.requested_url FROM lexgraph.source_snapshot s JOIN lexgraph.source_acquisition a USING(sha256)) a),
 'integrity',
 NOT EXISTS(SELECT 1 FROM lexgraph.text_version v WHERE
  (SELECT coalesce(jsonb_agg(jsonb_build_array(s.sha256,s.url,s.locator) ORDER BY s.sha256,s.url,s.locator),'[]') FROM lexgraph.version_source s WHERE s.version_id=v.id) IS DISTINCT FROM
  (SELECT coalesce(jsonb_agg(jsonb_build_array(s->>'snapshot_sha256',s->>'url',s->>'locator') ORDER BY s->>'snapshot_sha256',s->>'url',s->>'locator'),'[]') FROM jsonb_array_elements(v.details->'sources') s))
 AND NOT EXISTS(SELECT 1 FROM lexgraph.human_review h WHERE h.id<>h.approval_document->>'review_id' OR h.reviewer<>h.approval_document->>'reviewer' OR h.recorded_at IS DISTINCT FROM (h.approval_document->>'recorded_at')::timestamptz)
);
COMMIT;
"""


class PostgresGraphStore:
    @staticmethod
    def snapshot(expected, *, database='lexgraph_pk_v2', container='lexgraph-pk-db', sql=psql):
        if not re.fullmatch(r'[0-9a-f]{64}', expected.bundle_sha256):
            raise ValueError('Invalid accepted bundle identity')
        encoded = base64.b64encode(expected.bundle_sha256.encode()).decode()
        value = "convert_from(decode('" + encoded + "','base64'),'UTF8')"
        data = json.loads(sql(EXPORT_SQL % {'hash': value}, container=container, database=database))
        if data.pop('integrity', False) is not True:
            raise ValueError('Stored provenance/review integrity differs')
        return GraphSnapshot(data, expected_sha256=expected.sha256)
