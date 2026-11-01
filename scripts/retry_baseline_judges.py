#!/usr/bin/env python3
"""Retry failed judge calls without regenerating successful retry answers."""
import hashlib
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_flat_evaluation import inputs, LiveJudge
from src.baseline.provider import chat_model, sanitized_failure
from eval.harness.core import score, aggregate
from eval.harness.judge import validate_decision


def main():
    _, cases, _, registry, _ = inputs()
    by_id = {q['id']: q for q in cases}
    summary_path = ROOT / 'results/flat-baseline-sequential-retry.json'
    summary = json.loads(summary_path.read_text())
    original = json.loads((ROOT / 'results/flat-baseline-heldout.json').read_text())
    judge = LiveJudge(chat_model())
    review = (ROOT / summary['review_pack']).read_text()
    folder = (ROOT / summary['review_pack']).parent / ('judge-followup-' + uuid.uuid4().hex[:8])
    folder.mkdir(exist_ok=False)
    calls = 0
    for system, records in summary['retry_records'].items():
        for identity, record in records.items():
            report = json.loads((ROOT / record['report_directory'] / 'report.json').read_text())
            row = report['outputs'][0]
            if row['output']['status'] != 'ok' or row['judgment'] is not None:
                continue
            if judge.model.config != report['manifests']['judge_model']:
                raise ValueError('Judge configuration changed')
            if calls:
                time.sleep(15)
            calls += 1
            try:
                audit = judge(by_id[identity], row['output'], registry)
                decision = validate_decision(audit['decision'], row['output'], by_id[identity])
            except Exception as exc:
                audit = {'failure': sanitized_failure(exc)}
                decision = None
            path = folder / (system + '-' + identity.replace('/', '-') + '.json')
            path.write_text(json.dumps({'id': identity, 'parent_retry_sha256': record['logical_sha256'], 'judge_audit': audit, 'decision': decision}, indent=2) + '\n')
            record['judge_followup'] = str(path.relative_to(ROOT))
            record['judge_followup_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            record['score'] = score(by_id[identity], row['output'], registry, system, decision)
            record['judgment_error'] = None if decision is not None else 'Follow-up judge still pending'
            review += '\n## Follow-up judge: ' + system + ' ' + identity + '\n\nSuccessful generated answer above is unchanged. Original failed judge audit is preserved.\n\n' + json.dumps(decision, ensure_ascii=False) + '\n'
            print(json.dumps({'system': system, 'id': identity, 'judge_pending': decision is None}), flush=True)
    for system, prior in original['systems'].items():
        replacements = summary['retry_records'].get(system, {})
        merged = [replacements[sc['id']]['score'] if sc['id'] in replacements else sc for sc in prior['effective_scores']]
        summary['systems'][system]['provisional_aggregate_after_retries'] = aggregate(merged)
    pack = folder / 'owner-review.md'
    pack.write_text(review)
    summary.update({'review_pack': str(pack.relative_to(ROOT)), 'review_pack_sha256': hashlib.sha256(pack.read_bytes()).hexdigest(), 'judge_followup_calls': calls, 'recorded_at': datetime.now(timezone.utc).isoformat()})
    summary['source_sha256'][str(Path(__file__).relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (folder / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    summary_path.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'review_pack': summary['review_pack'], 'accuracy': {s: v['provisional_aggregate_after_retries']['accuracy'] for s, v in summary['systems'].items()}}), flush=True)


if __name__ == '__main__':
    main()
