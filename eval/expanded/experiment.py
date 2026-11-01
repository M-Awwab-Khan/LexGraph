"""Versioned expanded retrieval experiment; preserves the frozen Spec 005 code."""
from copy import deepcopy
from pathlib import Path
import json
from src.graph.store import GraphSnapshot, canonical_day
from src.ingest.review import digest, normalized_json
from src.baseline.corpus import build_corpus
from src.baseline.index import PgVectorIndex, validate_index, vectors_valid, vector_text
from src.retrieval.expand import expand, RetrievalConfig
from eval.expanded.prepare import require_approval, DAY, UNTIL
from eval.retrieval.metrics import aggregate

ROOT = Path(__file__).resolve().parents[2]
DATABASE = 'lexgraph_pk_expanded_v1'
BUDGETS = (4, 8, 16)


def approved_inputs(root=ROOT):
    folder = root / 'data/processed/evaluation/expanded'
    candidates = json.loads((folder / 'corpus-candidates.json').read_text())
    gold = json.loads((folder / 'gold-candidates.json').read_text())
    ledger = json.loads((root / 'docs/reviews/expanded-owner-2026-10-14.json').read_text())
    require_approval(candidates, gold, ledger)
    flagged = [q['id'] for q in gold if q['legal_judgment']]
    if ledger.get('reference_resolution_cases') != flagged:
        raise ValueError('Flagged reference mappings lack approval')
    for name, sha in ledger['review_pack_sha256'].items():
        if digest((folder / name).read_text()) != sha:
            raise ValueError('Approved review pack changed')
    legacy = json.loads((root / 'data/processed/ingest/bundle.json').read_text())
    if legacy['bundle_sha256'] != candidates['legacy_graph_sha256']:
        raise ValueError('Legacy structural inventory changed')
    GraphSnapshot.from_bundle(legacy, expected_bundle_sha256=candidates['legacy_graph_sha256'])
    bundle = project(candidates, ledger, legacy)
    snapshot = GraphSnapshot.from_bundle(bundle)
    return candidates, gold, ledger, bundle, snapshot, build_corpus(bundle)


def project(candidates, ledger, legacy):
    """Only approved point text is promoted; legacy versions stay in their DB."""
    rid = ledger['review_id']
    versions = []
    for unit in candidates['units']:
        versions.append({**deepcopy(unit), 'verified': True, 'eval_eligible': True,
                         'covered_from': DAY, 'covered_until': UNTIL, 'tier': 'A',
                         'review_id': rid, 'state': 'present', 'supersedes': None,
                         'review_status': 'owner-approved-edition-point'})
    relations = []
    for link in candidates['relations']:
        relations.append({**deepcopy(link), 'version_id': link['source_unit_id'],
                          'verified': True, 'eval_eligible': True, 'tier': 'A',
                          'review_id': rid, 'covered_from': DAY, 'covered_until': UNTIL,
                          'scope': {'evidence_version_id': link['source_unit_id'],
                                    'literal_reference': link['literal_reference'],
                                    'reference_resolution': link.get('reference_resolution', 'explicit article number'),
                                    'scope_note': link['scope_note']}})
    events = [{'id': 'change/' + v['id'], 'version_id': v['id'], 'on': DAY,
               'kind': 'coverage-baseline', 'instrument': None, 'sources': v['sources'],
               'review_id': rid, 'meaning': 'Owner-reviewed edition point; not legal commencement'}
              for v in versions]
    bundle = {'version': 'expanded-point-graph-v1', 'nodes': deepcopy(legacy['nodes']),
              'versions': versions, 'relations': relations, 'change_events': events,
              'operations': [], 'instruments': [], 'sources': deepcopy(legacy['sources']),
              'review': {'review_id': rid, 'reviewer': ledger['reviewer'],
                         'recorded_at': ledger['recorded_at']},
              'approval_sha256': digest(normalized_json(ledger)),
              'scope': candidates['scope']}
    bundle['bundle_sha256'] = digest(normalized_json(bundle))
    return bundle


class ExpandedPgIndex(PgVectorIndex):
    """Same exact pgvector ranking, with an explicit larger bounded limit."""
    def search(self, query, day, limit=16):
        canonical_day(day)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
            raise ValueError('Invalid expanded retrieval limit')
        if vectors_valid([query], 1) != self.index['manifest']['dimension']:
            raise ValueError('Query dimension mismatch')
        identity = self.index['manifest']['index_id']; vector = vector_text(query)
        rows = json.loads(self._sql(f"SELECT coalesce(json_agg(r),'[]'::json) FROM (SELECT id,embedding <=> '{vector}'::vector AS distance FROM baseline.chunk WHERE index_id='{identity}' AND covered_from<='{day}'::date AND '{day}'::date<covered_until ORDER BY distance,id LIMIT {limit}) r;"))
        chunks = {c['id']: c for c in self.index['chunks']}
        return [{**chunks[r['id']], 'distance': r['distance']} for r in rows]


def check_corpus(index, corpus):
    validate_index(index)
    if index['manifest']['corpus_sha256'] != corpus['corpus_sha256'] or index['chunks'] != corpus['chunks']:
        raise ValueError('Expanded vector corpus changed')
    # One complete document per evidence unit prevents chunk/whole-unit unfairness.
    ids = [c['evidence_units'][0] for c in index['chunks']]
    if len(set(ids)) != len(ids) or any(len(c['evidence_units']) != 1 or c['span_start'] != 0 or c['span_end'] != len(c['text']) for c in index['chunks']):
        raise ValueError('Expanded experiment requires one complete chunk per unit')


def retrieve(snapshot, ranked, day, budget):
    seeds = []
    for chunk in ranked:
        identity = chunk['evidence_units'][0]
        if identity in snapshot._versions and identity not in seeds:
            seeds.append(identity)
            if len(seeds) == 3: break
    result = expand(snapshot, seeds, day, config=RetrievalConfig(evidence_budget=budget))
    result['status'] = 'ok' if result['evidence_ids'] else 'unknown'
    flat = {'status': 'ok' if ranked else 'unknown',
            'evidence_ids': [c['evidence_units'][0] for c in ranked[:budget]]}
    return result, flat


def ranking_parity(actual, reference, prefix=16, tolerance=1e-6):
    """Float32 pgvector can reorder numerically tied tail rows; evidence must match."""
    a = {r['id']: r['distance'] for r in actual}; b = {r['id']: r['distance'] for r in reference}
    same_ids = set(a) == set(b)
    error = max((abs(a[i] - b[i]) for i in a), default=0.) if same_ids else None
    head = [r['id'] for r in actual[:prefix]] == [r['id'] for r in reference[:prefix]]
    full = [r['id'] for r in actual] == [r['id'] for r in reference]
    # Tail inversions are accepted only inside the same numeric error bound;
    # a materially different rank is still an implementation failure.
    tail = same_ids and all(x['id'] == y['id'] or abs(a[x['id']] - a[y['id']]) <= 2 * tolerance
                            for x, y in zip(actual, reference))
    return {'passed': bool(same_ids and head and error <= tolerance and tail),
            'full_rank_equal': full, 'selected_prefix_equal': head,
            'maximum_distance_error': error, 'distance_tolerance': tolerance}


def summarize(rows, gold):
    cases = {q['id']: q for q in gold}
    result = {'all': aggregate(rows), 'splits': {}, 'types': {}}
    for split in ('dev', 'test'):
        selected = [r for r in rows if cases[r['id']]['split'] == split]
        panel = aggregate(selected)
        families = {}
        for r in selected:
            for family in cases[r['id']]['article_families']:
                families.setdefault(family, []).append(r)
        macros = [aggregate(rs) for rs in families.values()]
        panel['article_family_count'] = len(families)
        panel['family_macro_gold_recall'] = mean(m['gold_unit_recall']['value'] for m in macros)
        panel['family_macro_all_required'] = mean(m['all_required_recall']['value'] for m in macros)
        result['splits'][split] = panel
    for kind in sorted({q['primary_type'] for q in gold}):
        result['types'][kind] = {split: aggregate([r for r in rows if cases[r['id']]['split'] == split and cases[r['id']]['primary_type'] == kind]) for split in ('dev', 'test')}
    return result


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None
