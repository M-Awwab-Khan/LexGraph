"""Synthetic strings are NOT legal fixtures; real facts use frozen approved IDs."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest
from src.graph import GraphAPI, GraphSnapshot, PostgresGraphStore
from src.graph.query import node_identity
from src.ingest.review import digest, normalized_json

ROOT = Path(__file__).resolve().parents[1]
P = 'article/175/clause/3/proviso'
E = 'schedule/1/part/I/subpart/III/entry/6'
S = {'snapshot_sha256': 'a' * 64, 'url': 'https://synthetic.invalid/fixture', 'locator': 'SYNTHETIC fixture, not legal text'}


def fixture_data():
    ids = [('part/7', 'Part', None), ('part/7/chapter/1', 'Chapter', 'part/7'),
           ('article/175', 'Article', 'part/7/chapter/1'), ('article/175B', 'Article', 'part/7/chapter/1'),
           ('article/175L', 'Article', 'part/7/chapter/1'), ('article/8', 'Article', None),
           ('article/175/clause/3', 'Clause', 'article/175'), (P, 'Clause', 'article/175/clause/3'),
           ('schedule/1', 'Schedule', None), (E, 'ScheduleEntry', 'schedule/1')]
    data = {'bundle_sha256': 'b' * 64,
            'review': {'review_id': 'synthetic-review', 'reviewer': 'Synthetic fixture reviewer', 'recorded_at': '2026-01-01T00:00:00Z'},
            'sources': [{'sha256': S['snapshot_sha256'], 'requested_url': S['url'], 'size_bytes': 100}],
            'nodes': [{'id': identity, 'kind': kind, 'parent': parent, 'label': 'SYNTHETIC ' + identity, 'sources': [S]} for identity, kind, parent in ids],
            'versions': [], 'relations': [], 'operations': [], 'instruments': [], 'change_events': [], 'amends': []}
    for number, assent, effective, sunset in [('21', '2015-01-07', '2015-01-07', '2017-01-07'), ('23', '2017-03-30', '2017-01-07', '2019-01-07')]:
        data['instruments'].append({'id': number, 'kind': 'enacted-amendment', 'assent_on': assent, 'effective_on': effective, 'published_on': None, 'sunset_exclusive': sunset, 'review_id': 'synthetic-review', 'sources': [S]})
        op = {'id': 'synthetic-operation/' + number, 'instrument': number, 'section': 'synthetic', 'amending_text': 'SYNTHETIC UNREVIEWED OPERATION', 'target_nodes': [P, E], 'effective_on': effective, 'sources': [S]}
        data['operations'].append(op)
        data['amends'].extend({'operation_id': op['id'], 'target_node': node, 'instrument_id': number, 'effective_on': effective} for node in [P, E])
    for node in [P, E]:
        previous = None
        for start, end, state, instrument, kind in [('2015-01-06', '2015-01-07', 'absent', None, 'coverage-baseline'), ('2015-01-07', '2017-01-07', 'present', '21', 'amendment'), ('2017-01-07', '2019-01-07', 'present', '23', 'amendment'), ('2019-01-07', '2020-01-01', 'absent', '23', 'expiry')]:
            text = 'SYNTHETIC REVIEWED ' + node + ' ' + start if state == 'present' else ''
            identity = node + '/version/' + start
            data['versions'].append({'id': identity, 'node_id': node, 'text': text, 'text_sha256': digest(text), 'representation': 'synthetic', 'tier': 'B', 'state': state, 'verified': True, 'eval_eligible': True, 'review_id': 'synthetic-review', 'covered_from': start, 'covered_until': end, 'supersedes': previous, 'sources': [S]})
            data['change_events'].append({'id': 'change/' + identity, 'version_id': identity, 'on': start, 'kind': kind, 'instrument': instrument, 'review_id': 'synthetic-review', 'sources': [S]})
            previous = identity
    for node, tier in [('article/8', 'C'), ('article/175', 'U')]:
        text = 'POISON_UNREVIEWED_WORDING_' + tier
        data['versions'].append({'id': node + '/context', 'node_id': node, 'text': text, 'text_sha256': digest(text), 'representation': 'synthetic', 'tier': tier, 'state': 'context', 'verified': False, 'eval_eligible': False, 'review_id': None, 'covered_from': None, 'covered_until': None, 'supersedes': None, 'sources': [S]})
    for start, end in [('2015-01-07', '2017-01-07'), ('2017-01-07', '2019-01-07')]:
        for kind in ['EXEMPTS', 'REFERS_TO']:
            data['relations'].append({'id': kind + '/' + start, 'kind': kind, 'from_node': E if kind == 'EXEMPTS' else P, 'to_node': 'article/8' if kind == 'EXEMPTS' else E, 'version_id': E + '/version/' + start, 'covered_from': start, 'covered_until': end, 'verified': True, 'review_id': 'synthetic-review', 'tier': 'B', 'sources': [S], 'scope': {'target_clauses': ['1', '2'], 'via': '8(3)(b)', 'qualification': 'SYNTHETIC CONDITIONAL SCOPE', 'is_general_constitutionality_reasoning': False} if kind == 'EXEMPTS' else {'qualifier': 'SYNTHETIC QUALIFIER', 'evidence_version_id': P + '/version/' + start}})
    return data


@pytest.fixture
def api():
    return GraphAPI(GraphSnapshot(fixture_data()), today=lambda: '2026-10-12')


@pytest.mark.parametrize('day,state,start', [
    ('2015-01-05', 'unknown', None), ('2015-01-06', 'absent', '2015-01-06'),
    ('2015-01-07', 'present', '2015-01-07'), ('2017-01-06', 'present', '2015-01-07'),
    ('2017-01-07', 'present', '2017-01-07'), ('2019-01-06', 'present', '2017-01-07'),
    ('2019-01-07', 'absent', '2019-01-07'), ('2020-01-01', 'unknown', None),
])
def test_half_open_dates_and_absence(api, day, state, start):
    result = api.get_article(P, day)
    assert result['status'] == state
    assert (result['version']['covered_from'] if result['version'] else None) == start
    if state == 'absent': assert result['version']['text'] == '' and result['version']['sources']


def test_default_date_missing_identity_and_no_parent_assembly(api):
    assert api.get_article(P)['as_of'] == '2026-10-12'
    assert api.get_article(P)['assumed_date'] is True
    assert api.get_article(P, '2017-01-07')['assumed_date'] is False
    assert api.get_article(999, '2017-01-07')['status'] == 'not_found'
    assert api.get_article(175, '2017-01-07')['version'] is None
    assert api.get_article('article/175/clause/3', '2017-01-07')['status'] == 'unknown'
    assert node_identity('175B') == 'article/175B'


@pytest.mark.parametrize('day,count', [('2015-01-06', 0), ('2015-01-07', 1), ('2017-01-06', 1), ('2017-01-07', 1), ('2019-01-07', 0), ('2026-10-12', 0)])
def test_qualified_relations_and_bounded_empty_scope(api, day, count):
    exemptions = api.exemptions(8, day)
    refs = api.cross_refs(175, day)
    assert len(exemptions['items']) == len(refs['items']) == count
    assert exemptions['scope_note'] and refs['scope_note']
    if count:
        item = exemptions['items'][0]
        assert item['relation']['scope']['target_clauses'] == ['1', '2']
        assert item['relation']['scope']['qualification'] == 'SYNTHETIC CONDITIONAL SCOPE'
        assert item['target']['reviewed_text_status'] == 'unknown'
        assert len(refs['items'][0]['evidence_versions']) == 2
        assert refs['items'][0]['relation']['from_node'] == P
    if day == '2019-01-07': assert exemptions['coverage_status'] == 'covered'
    if day == '2026-10-12': assert exemptions['coverage_status'] == 'unknown'
    assert not api.cross_refs(175, day, include_descendants=False)['items']


def test_history_distinguishes_assent_effect_and_expiry(api):
    items = api.amendment_history(P, '2017-01-07')['items']
    assert [i['event']['kind'] for i in items] == ['coverage-baseline', 'amendment', 'amendment', 'expiry']
    assert [i['relative_to_as_of'] for i in items] == ['past', 'past', 'current', 'future']
    assert items[2]['instrument']['assent_on'] == '2017-03-30'
    assert items[2]['instrument']['effective_on'] == '2017-01-07'
    assert items[3]['event']['on'] == items[3]['instrument']['sunset_exclusive']
    assert 'amending_text' not in items[2]['operations'][0]
    assert items[2]['operations'][0]['amending_text_verified'] is False
    assert len(api.amendment_history(175, '2017-01-07')['items']) == 4
    assert api.amendment_history(175, '2017-01-07', include_descendants=False)['status'] == 'unknown'


def test_children_structure_and_depth(api):
    children = api.children('part/7/chapter/1', '2017-01-07')
    assert [i['node']['id'] for i in children['items']] == ['article/175', 'article/175B', 'article/175L']
    assert all(i['status'] == 'unknown' for i in children['items'])
    result = api.children(175, '2017-01-07', recursive=True)
    assert [(i['node']['id'], i['depth']) for i in result['items']] == [('article/175/clause/3', 1), (P, 2)]
    assert result['items'][1]['status'] == 'present'
    limited = api.children(175, '2017-01-07', recursive=True, max_depth=1)
    assert limited['truncated'] and len(limited['items']) == 1
    assert api.children('175B', '2017-01-07')['items'] == []


def test_no_unreviewed_wording_or_model_dependency(api, monkeypatch):
    import socket
    monkeypatch.setattr(socket, 'socket', lambda *a, **k: (_ for _ in ()).throw(AssertionError('Network forbidden')))
    responses = [getattr(api, method)(175 if method != 'exemptions' else 8, '2017-01-07') for method in ('get_article', 'amendment_history', 'cross_refs', 'exemptions', 'children')]
    assert 'POISON_UNREVIEWED_WORDING' not in json.dumps(responses)
    assert 'SYNTHETIC UNREVIEWED OPERATION' not in json.dumps(responses)


def test_defensive_copies_and_input_order_independence(api):
    first = api.get_article(P, '2017-01-07'); first['version']['text'] = 'caller mutation'
    assert api.get_article(P, '2017-01-07')['version']['text'] != 'caller mutation'
    data = fixture_data()
    for key, value in data.items():
        if isinstance(value, list): value.reverse()
    other = GraphAPI(GraphSnapshot(data), today=lambda: '2026-10-12')
    assert other.children(175, '2017-01-07', recursive=True) == api.children(175, '2017-01-07', recursive=True)


@pytest.mark.parametrize('identity,day', [(True, '2017-01-07'), ('article/175;DROP TABLE node', '2017-01-07'), ('article//175', '2017-01-07'), (0, '2017-01-07'), (175, '20170107'), (175, '2017-02-30'), (175, '2017-01-07T00:00:00Z'), (175, '')])
def test_invalid_input(api, identity, day):
    with pytest.raises(ValueError): api.get_article(identity, day)


@pytest.mark.parametrize('depth', [0, -1, True, 33, '2'])
def test_invalid_depth(api, depth):
    with pytest.raises(ValueError): api.children(175, '2017-01-07', recursive=True, max_depth=depth)


def corrupt(data, kind):
    if kind == 'hash': data['versions'][1]['text'] += 'mutation'
    elif kind == 'source': data['versions'][1]['sources'] = []
    elif kind == 'source-url': data['versions'][1]['sources'] = [{**S, 'url': 'https://wrong.invalid'}]
    elif kind == 'tier': data['versions'][1]['tier'] = 'C'
    elif kind == 'review': data['versions'][1]['review_id'] = 'unapproved'
    elif kind == 'review-missing': data['review']['reviewer'] = ''
    elif kind == 'hierarchy-cycle': data['nodes'][0]['parent'] = P
    elif kind == 'dangling-parent': data['nodes'][0]['parent'] = 'missing'
    elif kind == 'overlap': data['versions'][1]['covered_from'] = '2015-01-06'
    elif kind == 'predecessor': data['versions'][2]['supersedes'] = None
    elif kind == 'version-cycle': data['versions'][0]['supersedes'] = data['versions'][1]['id']
    elif kind == 'duplicate': data['nodes'].append(deepcopy(data['nodes'][0]))
    elif kind == 'event': data['change_events'].pop()
    elif kind == 'effect': data['instruments'][1]['effective_on'] = '2017-03-30'
    elif kind == 'link': data['amends'].pop()
    elif kind == 'relation-evidence': data['relations'][1]['scope']['evidence_version_id'] = 'article/175/context'
    elif kind == 'exemption-scope': data['relations'][0]['scope']['target_clauses'] = ['1', '2', '3']
    elif kind == 'unverified-dated': data['versions'][-1]['covered_from'] = '2017-01-07'


@pytest.mark.parametrize('kind', ['hash', 'source', 'source-url', 'tier', 'review', 'review-missing', 'hierarchy-cycle', 'dangling-parent', 'overlap', 'predecessor', 'version-cycle', 'duplicate', 'event', 'effect', 'link', 'relation-evidence', 'exemption-scope', 'unverified-dated'])
def test_corruption_rejected(kind):
    data = deepcopy(fixture_data()); corrupt(data, kind)
    with pytest.raises(ValueError): GraphSnapshot(data)


def test_postgres_transport_read_only_and_pin():
    snapshot = GraphSnapshot(fixture_data()); seen = []
    def sql(statement, **kwargs):
        seen.append(statement)
        return json.dumps({**fixture_data(), 'integrity': True})
    assert PostgresGraphStore.snapshot(snapshot, sql=sql).sha256 == snapshot.sha256
    assert 'REPEATABLE READ READ ONLY' in seen[0] and 'COMMIT' in seen[0]
    with pytest.raises(ValueError, match='integrity'):
        PostgresGraphStore.snapshot(snapshot, sql=lambda *a, **kw: json.dumps({**fixture_data(), 'integrity': False}))
    data = fixture_data(); data['versions'][1]['text'] = 'damaged table'
    with pytest.raises(ValueError, match='differs'):
        PostgresGraphStore.snapshot(snapshot, sql=lambda *a, **kw: json.dumps({**data, 'integrity': True}))


@pytest.mark.local_sources
def test_real_approved_boundaries_history_qualifications_and_frozen_eval():
    from eval.graph.evaluate import evaluate
    snapshot = GraphSnapshot.accepted(); api = GraphAPI(snapshot)
    pack = json.loads((ROOT / 'eval/graph/cases.json').read_text())
    result = evaluate(api, pack)
    assert result['passed'] == result['attempted'] == 85
    assert api.get_article('article/175/clause/1', '2011-01-01')['version']['covered_from'] == '2011-01-01'
    assert api.get_article('article/175/clause/1', '2025-11-13')['version']['covered_from'] == '2025-11-13'
    history = api.amendment_history(P, '2017-01-07')['items']
    assert history[2]['instrument']['assent_on'] == '2017-03-30'
    assert history[2]['instrument']['effective_on'] == '2017-01-07'
    for r in snapshot.relations.values():
        for day in [r['covered_from'], r['covered_until']]:
            output = api.cross_refs(r['from_node'], day) if r['kind'] == 'REFERS_TO' else api.exemptions(r['to_node'], day)
            matching = [x for x in output['items'] if x['relation']['id'] == r['id']]
            assert bool(matching) == (day == r['covered_from'])
            if matching: assert matching[0]['relation']['scope'] == r['scope'] and matching[0]['relation']['sources'] == r['sources']
    assert 'text' not in api.get_article('article/8', '2015-01-07')['node']
    assert api.children('part/7/chapter/1', '2017-01-07')['structure_note']


@pytest.mark.local_sources
def test_cli_date_and_safe_errors():
    command = [sys.executable, '-m', 'src.graph', 'get_article', P, '--store', 'bundle', '--as-of']
    response = subprocess.run(command + ['2019-01-07'], capture_output=True, text=True)
    assert response.returncode == 0 and json.loads(response.stdout)['status'] == 'absent'
    error = subprocess.run(command + ['2019-02-30'], capture_output=True, text=True)
    assert error.returncode == 1 and json.loads(error.stdout)['status'] == 'error'


def test_snapshot_cannot_be_changed_through_input_or_public_views():
    data = fixture_data(); snapshot = GraphSnapshot(data)
    data['versions'][1]['text'] = 'input mutation'
    versions = snapshot.versions; versions[P + '/version/2015-01-07']['text'] = 'view mutation'
    api = GraphAPI(snapshot)
    assert api.get_article(P, '2015-01-07')['version']['text'].startswith('SYNTHETIC REVIEWED')


def test_all_methods_record_default_date(api):
    for method in ('get_article', 'amendment_history', 'cross_refs', 'exemptions', 'children'):
        result = getattr(api, method)(8 if method == 'exemptions' else 175)
        assert result['as_of'] == '2026-10-12' and result['assumed_date'] is True


@pytest.mark.parametrize('method', ['amendment_history', 'cross_refs'])
def test_bad_descendant_flag_rejected_even_for_missing_node(api, method):
    with pytest.raises(ValueError, match='boolean'):
        getattr(api, method)(999, '2017-01-07', include_descendants='yes')


def test_cli_invalid_requests_do_not_read_database(monkeypatch, capsys):
    from src.graph.__main__ import main
    def fail(): raise AssertionError('Invalid request must not load graph')
    monkeypatch.setattr(GraphSnapshot, 'accepted', fail)
    for args in [('get_article', '175', '--as-of', '2017-02-30'), ('get_article', '175', '--max-depth', '1')]:
        monkeypatch.setattr(sys, 'argv', ['graph', *args])
        assert main() == 1
        assert json.loads(capsys.readouterr().out)['status'] == 'error'
