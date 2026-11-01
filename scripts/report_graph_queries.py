#!/usr/bin/env python3
"""Measure deterministic graph facts/parity; no model answer benchmark here."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eval.graph.evaluate import evaluate, database_fingerprint
from src.graph import GraphAPI, GraphSnapshot, PostgresGraphStore
from src.ingest.review import digest, normalized_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--database', default='lexgraph_pk_v2')
    args = parser.parse_args()
    pack = json.loads((ROOT / 'eval/graph/cases.json').read_text())
    expected = GraphSnapshot.accepted(ROOT)
    before = database_fingerprint(database=args.database) if not args.offline else None
    snapshot = expected if args.offline else PostgresGraphStore.snapshot(expected, database=args.database)
    api = GraphAPI(snapshot)
    actual = evaluate(api, pack)
    repeated = evaluate(api, pack)
    reference = evaluate(GraphAPI(expected), pack)
    relations = []
    for relation in expected.relations.values():
        days = [relation['covered_from'], (date.fromisoformat(relation['covered_until']) - timedelta(days=1)).isoformat(), relation['covered_until']]
        for day in days:
            response = api.cross_refs(relation['from_node'], day) if relation['kind'] == 'REFERS_TO' else api.exemptions(relation['to_node'], day)
            matches = [x for x in response['items'] if x['relation']['id'] == relation['id']]
            correct = len(matches) == (0 if day == relation['covered_until'] else 1)
            if matches:
                ids = {relation['version_id']}
                if relation['scope'].get('evidence_version_id'): ids.add(relation['scope']['evidence_version_id'])
                correct = correct and matches[0]['relation'] == relation and {v['id'] for v in matches[0]['evidence_versions']} == ids
            relations.append({'relation_id': relation['id'], 'as_of': day, 'passed': correct})
    after = database_fingerprint(database=args.database) if not args.offline else None
    report = {**actual, 'recorded_at': datetime.now(timezone.utc).isoformat(),
              'backend': 'frozen bundle' if args.offline else 'Postgres read-only snapshot',
              'repeat_logical_sha256': repeated['logical_sha256'], 'repeat_equal': repeated == actual,
              'bundle_parity_equal': reference == actual, 'model_calls': 0,
              'relation_boundary_checks': relations,
              'database': args.database if not args.offline else None,
              'table_fingerprints_before': before, 'table_fingerprints_after': after,
              'tables_unchanged': before == after if before is not None else None}
    passed = actual['passed'] == actual['attempted'] and repeated == actual and reference == actual and all(r['passed'] for r in relations) and (before == after)
    report['accepted_checks_passed'] = passed
    (ROOT / 'results/graph-query-eval.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'queries_passed': actual['passed'], 'queries_attempted': actual['attempted'],
                      'relation_checks_passed': sum(r['passed'] for r in relations), 'relation_checks_attempted': len(relations),
                      'repeat_equal': report['repeat_equal'], 'bundle_parity_equal': report['bundle_parity_equal'],
                      'tables_unchanged': report['tables_unchanged'], 'model_calls': 0,
                      'logical_sha256': actual['logical_sha256']}))
    return 0 if passed else 1


if __name__ == '__main__': sys.exit(main())
