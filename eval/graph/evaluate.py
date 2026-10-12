"""Evaluate frozen IDs/date expectations; retain full response hashes, no model."""
from src.ingest.review import digest, normalized_json


def evaluate(api, pack):
    unsigned = {k: v for k, v in pack.items() if k != 'sha256'}
    if digest(normalized_json(unsigned)) != pack['sha256']:
        raise ValueError('Frozen query cases changed')
    if api._snapshot.bundle_sha256 != pack['graph_bundle_sha256']:
        raise ValueError('Query graph does not match frozen fixtures')
    rows = []
    for case in pack['cases']:
        response = getattr(api, case['method'])(case['node_id'], case['as_of'], **case['kwargs'])
        expected = case['expected']
        actual = {}
        if 'status' in expected: actual['status'] = response['status']
        if 'version_id' in expected: actual['version_id'] = response['version']['id'] if response['version'] else None
        if 'relation_ids' in expected: actual['relation_ids'] = sorted(x['relation']['id'] for x in response['items'])
        if 'version_ids' in expected: actual['version_ids'] = [x['version']['id'] for x in response['items']]
        if 'event_ids' in expected: actual['event_ids'] = [x['event']['id'] for x in response['items']]
        if 'child_ids' in expected: actual['child_ids'] = sorted(x['node']['id'] for x in response['items'])
        rows.append({'id': case['id'], 'method': case['method'], 'passed': actual == expected,
                     'expected': expected, 'actual': actual, 'response_sha256': digest(normalized_json(response))})
    logical = {'kind': 'deterministic graph query checks; not model benchmark accuracy',
               'graph_bundle_sha256': pack['graph_bundle_sha256'], 'graph_snapshot_sha256': api._snapshot.sha256,
               'cases_sha256': pack['sha256'], 'attempted': len(rows), 'passed': sum(r['passed'] for r in rows), 'cases': rows}
    return {**logical, 'logical_sha256': digest(normalized_json(logical))}


def database_fingerprint(sql=None, database='lexgraph_pk_v2'):
    """Audit all existing graph and baseline tables; never write to the DB."""
    import json
    if sql is None:
        from src.ingest.load import psql
        sql = psql
    tables = json.loads(sql("SELECT json_agg(json_build_object('schema',schemaname,'table',tablename) ORDER BY schemaname,tablename) FROM pg_tables WHERE schemaname IN ('lexgraph','baseline')", database=database))
    def quoted(name): return '"' + name.replace('"', '""') + '"'
    return {t['schema'] + '.' + t['table']: sql("SELECT count(*)||':'||md5(coalesce(string_agg((to_jsonb(r)-'loaded_at')::text,E'\\n' ORDER BY (to_jsonb(r)-'loaded_at')::text),'')) FROM " + quoted(t['schema']) + '.' + quoted(t['table']) + ' r', database=database) for t in tables}
