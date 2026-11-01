#!/usr/bin/env python3
"""Approved expanded retrieval panel; exact pgvector/reference parity and replay."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
import uuid
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from eval.expanded.experiment import approved_inputs, DATABASE, BUDGETS, ExpandedPgIndex, check_corpus, retrieve, summarize, ranking_parity
from eval.graph.evaluate import database_fingerprint
from eval.harness.core import evidence_registry, validate_gold
from eval.retrieval.metrics import score
from src.baseline.index import make_index, reference_search
from src.baseline.provider import sanitized_failure
from src.ingest.load import psql
from src.ingest.sources import SourceCatalog
from src.ingest.review import digest, normalized_json
from src.retrieval.cache import CachedEmbeddings


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--cache-only', action='store_true')
    parser.add_argument('--pause-seconds', type=float, default=3); args = parser.parse_args()
    if args.pause_seconds < 0: raise ValueError('Invalid pacing')
    gate = json.loads((ROOT / 'docs/expanded-implementation.json').read_text())
    for path, sha in gate['source_sha256'].items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != sha:
            raise ValueError('Frozen experiment implementation changed: ' + path)
    candidates, gold, ledger, bundle, snapshot, corpus = approved_inputs()
    catalog = SourceCatalog(ROOT)
    catalog.require(candidates['primary_source']['sha256'], candidates['primary_source']['requested_url'])
    registry = evidence_registry(bundle)
    approvals = {q['id']: {'case_sha256': digest(normalized_json(q)), 'reviewer': ledger['reviewer'],
                          'reviewed_at': ledger['reviewed_at'], 'judgment_approved': True} for q in gold}
    for q in gold: validate_gold(q, registry, approvals)
    folder = ROOT / 'data/processed/evaluation/expanded'; before = database_fingerprint()
    (folder / 'approved-bundle.json').write_text(json.dumps(bundle, indent=2) + '\n')
    (folder / 'approved-corpus.json').write_text(json.dumps(corpus, indent=2) + '\n')
    index_path = folder / 'index.json'; document_calls = 0
    if index_path.exists():
        index = json.loads(index_path.read_text())
    else:
        if args.cache_only: raise ValueError('No approved expanded index; live calls disabled')
        from eval.expanded.provider import SequentialDocuments
        embedder = SequentialDocuments(folder / 'document-vectors', args.pause_seconds)
        index = make_index(corpus, embedder); document_calls = embedder.calls
        index_path.write_text(json.dumps(index) + '\n')
    check_corpus(index, corpus)
    if psql(f"SELECT count(*) FROM pg_database WHERE datname='{DATABASE}'", database='postgres') == '0':
        psql('CREATE DATABASE ' + DATABASE, database='postgres')
    psql('CREATE EXTENSION IF NOT EXISTS vector', database=DATABASE)
    store = ExpandedPgIndex(index, database=DATABASE)
    store.load()
    expanded_before = database_fingerprint(database=DATABASE)
    if args.cache_only:
        class Disabled:
            config = {**index['manifest']['embedding_config'], 'query_http_attempts': 1}
            def query(self, text): raise ValueError('Uncached query; live calls disabled')
        provider = Disabled()
    else:
        from src.retrieval.provider import QueryEmbeddings
        provider = QueryEmbeddings()
        # Match the recorded document configuration for stable cache descriptors.
        provider.config = {**provider.config, 'document_http_attempts': 1}
    for key in ('provider', 'model', 'query_task', 'auto_truncate'):
        if provider.config[key] != index['manifest']['embedding_config'][key]: raise ValueError('Embedding configuration changed')
    cache = CachedEmbeddings(provider, folder / 'query-vectors', index['manifest']['dimension'])
    batch = ROOT / 'results/runs' / ('expanded-retrieval-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    batch.mkdir(parents=True)
    manifest = {'approval_sha256': digest(normalized_json(ledger)), 'corpus_sha256': corpus['corpus_sha256'],
                'gold_sha256': ledger['gold_sha256'], 'graph_sha256': snapshot.sha256,
                'index_manifest': index['manifest'], 'budgets': list(BUDGETS), 'primary_budget': 16,
                'graph_config': {'entry_k': 3, 'max_hops': 2, 'node_limit': 64},
                'package_versions': {name: importlib.metadata.version(name) for name in ('google-genai', 'google-auth', 'requests', 'python-dotenv')},
                'implementation': gate, 'concurrency': 1, 'pause_seconds': args.pause_seconds}
    (batch / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    records = []; scores = {f'{system}{budget}': [] for system in ('graph', 'flat') for budget in BUDGETS}
    for q in sorted(gold, key=lambda q: (q['split'] != 'dev', q['id'])):
        outputs = {}; parity = True; failure = None; rank_audit = None
        try:
            if not any(v['covered_from'] <= q['as_of'] < v['covered_until'] for v in bundle['versions']):
                outputs = {s: {'status': 'unknown', 'evidence_ids': []} for s in scores}
            else:
                if cache.provider_attempts and not args.cache_only: time.sleep(args.pause_seconds)
                vector = cache.query(q['question'])
                ranked = store.search(vector, q['as_of'], len(index['chunks']))
                reference = reference_search(index, vector, q['as_of'], len(index['chunks']))
                rank_audit = ranking_parity(ranked, reference)
                parity = rank_audit['passed']
                if not parity: raise ValueError('Selected evidence or cosine reference parity differs')
                for budget in BUDGETS:
                    graph, flat = retrieve(snapshot, ranked, q['as_of'], budget)
                    reference_graph, _ = retrieve(snapshot, reference, q['as_of'], budget)
                    if graph['logical_sha256'] != reference_graph['logical_sha256']:
                        raise ValueError('Expansion reference parity differs')
                    outputs[f'graph{budget}'] = graph; outputs[f'flat{budget}'] = flat
        except Exception as exc:
            failure = sanitized_failure(exc)
            outputs = {s: {'status': 'error', 'evidence_ids': []} for s in scores}
        case_scores = {s: score(q, output, registry, graph=s.startswith('graph')) for s, output in outputs.items()}
        for s, sc in case_scores.items(): scores[s].append(sc)
        record = {'id': q['id'], 'split': q['split'], 'type': q['primary_type'],
                  'outputs': {s: {'status': o['status'], 'evidence_ids': o['evidence_ids'],
                                 'logical_sha256': o.get('logical_sha256')} for s, o in outputs.items()},
                  'scores': case_scores, 'parity': parity, 'rank_audit': rank_audit, 'error': failure}
        records.append(record)
        (batch / (q['id'].replace('/', '-') + '.json')).write_text(json.dumps({'question': q['question'], 'record': record, 'graph_outputs': {s: o for s, o in outputs.items() if s.startswith('graph')}}, indent=2) + '\n')
        (batch / 'checkpoint.json').write_text(json.dumps(records, indent=2) + '\n')
        print(json.dumps({'id': q['id'], 'status': outputs['graph16']['status'], 'provider_attempts': cache.provider_attempts, 'error': failure}), flush=True)
    after = database_fingerprint(); expanded_after = database_fingerprint(database=DATABASE)
    systems = {s: summarize(rows, gold) for s, rows in scores.items()}
    logical = {'manifest': manifest, 'cases': records, 'systems': systems}
    report = {**logical, 'kind': 'Expanded retrieval-only stress panel; no generated-answer accuracy',
              'logical_sha256': digest(normalized_json(logical)), 'legacy_tables_unchanged': before == after,
              'expanded_tables_unchanged_during_queries': expanded_before == expanded_after,
              'legacy_fingerprints_before': before, 'legacy_fingerprints_after': after,
              'expanded_fingerprints_before': expanded_before, 'expanded_fingerprints_after': expanded_after,
              'document_provider_calls': document_calls, 'query_provider_attempts': cache.provider_attempts,
              'generation_calls': 0, 'judge_calls': 0, 'billed_cost': None,
              'run_directory': str(batch.relative_to(ROOT)), 'recorded_at': datetime.now(timezone.utc).isoformat(),
              'limitations': ['Template-driven exact-quote retrieval tasks, not answer accuracy',
                              'One independently reviewed edition point; no broader history certification',
                              'Shared provisions and multi-family questions are statistically dependent',
                              'Ten unsupported variants share one corpus-policy family',
                              'Frozen graph defaults; no tuning based on held-out outcomes',
                              'All failures included, one HTTP attempt, no silent retries']}
    (batch / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    destination = ROOT / 'results' / ('expanded-retrieval-replay.json' if args.cache_only else 'expanded-retrieval.json')
    destination.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'run_directory': report['run_directory'], 'logical_sha256': report['logical_sha256'],
                      'legacy_unchanged': before == after, 'query_attempts': cache.provider_attempts,
                      'heldout': {s: v['splits']['test'] for s, v in systems.items()}}), flush=True)
    return 0 if before == after and expanded_before == expanded_after and all(r['parity'] for r in records) else 1


if __name__ == '__main__': sys.exit(main())
