"""Larger-index parity, equal-budget guards and isolated reviewed projection."""
import json
from pathlib import Path
import pytest
from eval.expanded.experiment import ExpandedPgIndex, check_corpus, approved_inputs, retrieve, summarize, ranking_parity
from src.baseline.index import make_index, reference_search
from src.ingest.review import digest, normalized_json
from eval.harness.core import evidence_registry, validate_gold
from eval.retrieval.metrics import score


def synthetic_corpus(count=134):
    chunks = []
    for i in range(count):
        text = 'SYNTHETIC ' + str(i)
        c = {'evidence_units': ['synthetic/' + str(i)], 'covered_from': '2025-11-21',
             'covered_until': '2025-11-22', 'label': 'Synthetic', 'text': text,
             'span_start': 0, 'span_end': len(text), 'text_sha256': digest(text)}
        c['id'] = 'chunk/' + digest(normalized_json(c)); chunks.append(c)
    return {'chunks': chunks, 'corpus_sha256': digest(normalized_json(chunks))}


class SyntheticEmbedding:
    config = {'provider': 'fixture'}
    def documents(self, texts): return [[1., (i + 1) / 1000.] for i in range(len(texts))]


def test_cosine_rounding_cannot_change_selected_evidence():
    rows = [{'id': str(i), 'distance': i / 100.} for i in range(20)]
    near = [dict(r) for r in rows]; near[17]['distance'] = near[16]['distance'] + 1e-7
    swapped = near[:16] + [near[17], near[16]] + near[18:]
    assert ranking_parity(swapped, near)['passed']
    assert not ranking_parity(swapped, near)['full_rank_equal']
    changed_head = [near[1], near[0]] + near[2:]
    assert not ranking_parity(changed_head, near)['passed']
    far_tail = near[:18] + [near[19], near[18]]
    assert not ranking_parity(far_tail, near)['passed']
    wrong_distance = [dict(r) for r in near]; wrong_distance[19]['distance'] += 1e-4
    assert not ranking_parity(wrong_distance, near)['passed']


def test_large_pgvector_ranking_matches_reference_without_legacy_cap():
    corpus = synthetic_corpus(); index = make_index(corpus, SyntheticEmbedding())
    query = [1., .06]; expected = reference_search(index, query, '2025-11-21', 134)
    statements = []
    def sql(statement, database):
        statements.append(statement)
        assert database == 'fixture_expanded'
        return json.dumps([{'id': c['id'], 'distance': c['distance']} for c in expected])
    store = ExpandedPgIndex(index, database='fixture_expanded', sql=sql)
    assert store.search(query, '2025-11-21', 134) == expected
    assert 'LIMIT 134' in statements[0]
    check_corpus(index, corpus)
    with pytest.raises(ValueError): store.search(query, '2025-11-21', True)
    with pytest.raises(ValueError): store.search(query, '2025-11-21', 10001)
    with pytest.raises(ValueError): store.search(query, "2025-11-21'; DROP TABLE x", 134)
    assert reference_search(index, query, '2025-11-20', 134) == []


@pytest.mark.local_sources
def test_approved_projection_gold_and_equal_budget_closure():
    c, gold, ledger, bundle, snapshot, corpus = approved_inputs()
    assert len(snapshot.versions) == 120 and len(snapshot.relations) == 14
    assert len(corpus['chunks']) == 134
    assert all(v['covered_from'] == '2025-11-21' and v['covered_until'] == '2025-11-22' and v['supersedes'] is None and v['review_id'] == ledger['review_id'] for v in snapshot.versions.values())
    assert not bundle['instruments'] and not bundle['operations']
    registry = evidence_registry(bundle)
    for q in gold:
        validate_gold(q, registry, {q['id']: {'case_sha256': digest(normalized_json(q)),
                      'reviewer': ledger['reviewer'], 'reviewed_at': ledger['reviewed_at'], 'judgment_approved': True}})
    index = make_index(corpus, SyntheticEmbedding()); check_corpus(index, corpus)
    ranked = reference_search(index, [1., .06], '2025-11-21', 134)
    for budget in (4, 8, 16):
        graph, flat = retrieve(snapshot, ranked, '2025-11-21', budget)
        assert len(graph['evidence_ids']) <= budget and len(flat['evidence_ids']) == budget
        assert len(set(flat['evidence_ids'])) == budget
        sc = score(gold[0], graph, registry, graph=True)
        assert sc['closed_relations'] and sc['date_valid_numerator'] == sc['date_valid_denominator']
    assert all(not v['verified'] for v in c['units'])  # Signed originals remain unchanged.


def test_family_macro_includes_failures_and_disconnected_questions():
    cases = [{'id': 'a', 'split': 'test', 'primary_type': 'lookup', 'article_families': ['article/9']},
             {'id': 'b', 'split': 'test', 'primary_type': 'multi-provision', 'article_families': ['article/9', 'article/10']}]
    registry = {'v': {'verified': True, 'eval_eligible': True, 'covered_from': '2025-11-21', 'covered_until': '2025-11-22'}}
    q = {'id': 'a', 'primary_type': 'lookup', 'required_evidence': ['v'], 'as_of': '2025-11-21'}
    rows = [score(q, {'status': 'ok', 'evidence_ids': ['v']}, registry),
            score({**q, 'id': 'b', 'primary_type': 'multi-provision'}, {'status': 'error', 'evidence_ids': []}, registry)]
    out = summarize(rows, cases)['splits']['test']
    assert out['failures'] == 1 and out['gold_unit_recall']['value'] == .5
    assert out['article_family_count'] == 2 and out['family_macro_gold_recall'] == .25
