#!/usr/bin/env python3
"""Sequential, separately recorded retries of failed held-out requests."""
import json
import hashlib
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_flat_evaluation import inputs, LiveJudge, review_pack
from src.baseline.adapters import FlatAdapter, NoRetrievalAdapter
from src.baseline.provider import chat_model, VertexEmbeddings
from src.baseline.index import PgVectorIndex, validate_index
from src.baseline.corpus import accepted_corpus
from src.ingest.review import digest, normalized_json
from eval.harness.runner import run
from eval.harness.core import aggregate


def main():
    _, cases, _, registry, approval = inputs()
    by_id = {q['id']: q for q in cases}
    original = json.loads((ROOT / 'results/flat-baseline-heldout.json').read_text())
    metadata = json.loads((ROOT / 'docs/flat-index-manifest.json').read_text())
    index = json.loads((ROOT / metadata['cache_directory'] / 'index.json').read_text())
    validate_index(index)
    corpus = accepted_corpus(ROOT)
    if index['manifest']['index_id'] != metadata['index_id'] or index['chunks'] != corpus['chunks']:
        raise ValueError('Frozen index/corpus changed')
    model = chat_model()
    judge = LiveJudge(chat_model())
    embeddings = VertexEmbeddings()
    store = PgVectorIndex(index)
    store.check()
    gate = json.loads((ROOT / 'docs/reviews/baseline-calibration-owner.json').read_text())
    batch = ROOT / 'results/runs' / ('baseline-retry-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    batch.mkdir(parents=True, exist_ok=False)
    source_hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), *sorted((ROOT / 'src/baseline').glob('*.py'))]}
    retry_records = {}
    tasks = []
    for system, prior in original['systems'].items():
        report = json.loads((ROOT / prior['report_directory'] / 'report.json').read_text())
        expected = {k: report['manifests'][k] for k in ('index_id', 'generation_model', 'judge_model', 'judge_prompt', 'split_sha256')}
        if gate['configuration_sha256'] != digest(normalized_json(expected)) or model.config != expected['generation_model'] or judge.model.config != expected['judge_model']:
            raise ValueError('Retry model/configuration differs from approved calibration')
        adapter = FlatAdapter(store, embeddings, model, registry) if system == 'flat_rag' else NoRetrievalAdapter(model)
        for row in report['outputs']:
            if row['output']['status'] != 'ok':
                tasks.append((system, prior, report, row['id'], adapter))
    print(json.dumps({'batch': str(batch.relative_to(ROOT)), 'failed_requests': len(tasks), 'concurrency': 1, 'pause_seconds': 15}), flush=True)
    for position, (system, prior, parent, identity, adapter) in enumerate(tasks):
        if position:
            time.sleep(15)
        manifests = {**parent['manifests'], 'experiment': 'owner-requested sequential failed-request retry', 'parent_run_sha256': parent['logical_sha256'], 'retry_source_sha256': source_hashes, 'coverage_guard': 'local uncovered-date abstention; no remote embedding', 'concurrency': 1, 'pause_seconds': 15}
        report = run([by_id[identity]], adapter, registry, approval['approvals'], manifests=manifests, judge=judge, output_root=batch / system / identity.replace('/', '-'))
        folder = next((batch / system / identity.replace('/', '-')).iterdir())
        review_pack(folder, report, cases)
        row = report['outputs'][0]
        retry_records.setdefault(system, {})[identity] = {'report_directory': str(folder.relative_to(ROOT)), 'logical_sha256': report['logical_sha256'], 'status': row['output']['status'], 'judgment_error': row['judgment_error'], 'score': report['scores'][0]}
        (batch / 'checkpoint.json').write_text(json.dumps(retry_records, indent=2) + '\n')
        print(json.dumps({'system': system, 'id': identity, 'status': row['output']['status'], 'error': row['output'].get('error'), 'judge_pending': row['judgment'] is None, 'accuracy': report['aggregate']['accuracy']}), flush=True)
    systems = {}
    for system, prior in original['systems'].items():
        replacements = retry_records.get(system, {})
        merged = [replacements[sc['id']]['score'] if sc['id'] in replacements else sc for sc in prior['effective_scores']]
        systems[system] = {'original_accuracy': prior['aggregate']['accuracy'], 'retried': len(replacements), 'retry_failures': sum(r['status'] != 'ok' for r in replacements.values()), 'provisional_aggregate_after_retries': aggregate(merged), 'parent_run_sha256': prior['logical_sha256']}
    summary = {'kind': 'sequential failed-request retry follow-up; original results unchanged', 'recorded_at': datetime.now(timezone.utc).isoformat(), 'human_review_completed': False, 'concurrency': 1, 'pause_seconds': 15, 'retry_records': retry_records, 'systems': systems, 'source_sha256': source_hashes, 'limitations': ['Retry answers and judgments await separate owner review', 'Conditional follow-up combines original successes with one new attempt per failed request', 'Original first-run results remain the primary frozen report', 'Local uncovered-date guard is active; not an exact original implementation rerun']}
    lines = ['# Sequential failed-request retry review', '', 'Review all nine retry answers and judge decisions. Original results remain unchanged. Combined metrics are provisional.', '']
    for system, records in retry_records.items():
        for identity, record in records.items():
            folder = ROOT / record['report_directory']
            lines += ['## ' + system + ' ' + identity, '', (folder / 'human-review.md').read_text(), '']
    (batch / 'owner-review.md').write_text('\n'.join(lines))
    summary['review_pack'] = str((batch / 'owner-review.md').relative_to(ROOT))
    summary['review_pack_sha256'] = hashlib.sha256((batch / 'owner-review.md').read_bytes()).hexdigest()
    (batch / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (ROOT / 'results/flat-baseline-sequential-retry.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'review_pack': summary['review_pack'], 'systems': systems}), flush=True)


if __name__ == '__main__':
    main()
