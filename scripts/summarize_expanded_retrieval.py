#!/usr/bin/env python3
"""Render measured retrieval results without changing frozen retrieval behavior."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def percent(metric):
    if metric['value'] is None: return 'n/a'
    return f"{metric['numerator']}/{metric['denominator']} ({metric['value']:.1%})"


def main():
    report = json.loads((ROOT / 'results/expanded-retrieval.json').read_text())
    replay_path = ROOT / 'results/expanded-retrieval-replay.json'
    replay = json.loads(replay_path.read_text()) if replay_path.exists() else None
    index = json.loads((ROOT / 'eval/expanded/review-index.json').read_text())
    acquisition = json.loads((ROOT / 'docs/expanded-acquisition.json').read_text())
    systems = report['systems']
    lines = ['# Expanded retrieval evaluation', '',
             'Owner approved the new corpus, edition-point dates, reference mappings and gold on 14 October 2026. This panel measures evidence retrieval; no answers were generated or judged.', '',
             f"Corpus: {index['units']} reviewed text units across {index['articles']} articles, plus {index['proposed_reference_relations']} reviewed reference assertions. New questions: {index['question_counts']['test']} held-out / {index['question_counts']['dev']} dev. The older 43-question historical panel remains unchanged.", '',
             'Both systems use the same documents, dates, query vectors and unique-unit budgets. Graph uses three provision seeds, two hops and at most 64 visited nodes. Settings were frozen before the run.', '',
             '| Budget | Graph held-out gold-unit recall | Flat held-out gold-unit recall | Graph all-required cases | Flat all-required cases |',
             '|---:|---:|---:|---:|---:|']
    for budget in (4, 8, 16):
        graph = systems[f'graph{budget}']['splits']['test']; flat = systems[f'flat{budget}']['splits']['test']
        lines.append(f"| {budget} | {percent(graph['gold_unit_recall'])} | {percent(flat['gold_unit_recall'])} | {percent(graph['all_required_recall'])} | {percent(flat['all_required_recall'])} |")
    lines += ['', 'Primary comparison: budget 16. Budgets 4 and 8 are predefined sensitivity checks.', '',
              '| Held-out question type | Graph16 gold-unit recall | Flat16 gold-unit recall | Graph16 all-required | Flat16 all-required |',
              '|---|---:|---:|---:|---:|']
    for kind in sorted(systems['graph16']['types']):
        graph = systems['graph16']['types'][kind]['test']; flat = systems['flat16']['types'][kind]['test']
        lines.append(f"| {kind} | {percent(graph['gold_unit_recall'])} | {percent(flat['gold_unit_recall'])} | {percent(graph['all_required_recall'])} | {percent(flat['all_required_recall'])} |")
    comparable = [r for r in report['cases'] if r['split'] == 'test' and r['scores']['graph16']['recall_denominator']]
    wins = [r['id'] for r in comparable if r['scores']['graph16']['recall_numerator'] > r['scores']['flat16']['recall_numerator']]
    losses = [r['id'] for r in comparable if r['scores']['graph16']['recall_numerator'] < r['scores']['flat16']['recall_numerator']]
    equal = len(comparable) - len(wins) - len(losses)
    lines += ['', f'Paired held-out evidence recall at budget 16: graph wins {len(wins)}, losses {len(losses)}, ties {equal}. Unsupported cases are excluded from this paired recall count.',
              '', 'Graph win IDs: ' + (', '.join(wins) or 'none'), '', 'Graph loss IDs: ' + (', '.join(losses) or 'none'), '',
              '| Primary held-out aggregate | Graph16 | Flat16 |', '|---|---:|---:|']
    for name in ('family_macro_gold_recall', 'family_macro_all_required'):
        values = [systems[s]['splits']['test'][name] for s in ('graph16', 'flat16')]
        lines.append('| ' + name + ' | ' + ' | '.join(f'{v:.1%}' if v is not None else 'n/a' for v in values) + ' |')
    for name in ('failures', 'article_family_count', 'max_evidence_units'):
        lines.append('| ' + name + ' | ' + ' | '.join(str(systems[s]['splits']['test'][name]) for s in ('graph16', 'flat16')) + ' |')
    for name in ('date_validity', 'required_unknown'):
        lines.append('| ' + name + ' | ' + ' | '.join(percent(systems[s]['splits']['test'][name]) for s in ('graph16', 'flat16')) + ' |')
    lines += ['', '## Reproducibility and limitations', '',
              f"Document acquisition: {acquisition['total_successful_documents']} successful vectors in {acquisition['total_document_provider_attempts']} attempts, including {acquisition['total_document_failures']} read timeout before query scoring and an explicit resume reusing the 120 saved vectors. The successful benchmark invocation made {report['document_provider_calls']} document calls. Query provider attempts: {report['query_provider_attempts']}; generation/judge calls: zero. Query failures remain in denominators; document preparation failures are separately recorded in docs/expanded-acquisition.json.",
              f"Selected-evidence and numeric-distance reference checks: {all(r['parity'] for r in report['cases'])}. Unused numerically tied tail swaps: {sum(bool(r.get('rank_audit')) and not r['rank_audit']['full_rank_equal'] for r in report['cases'])} cases. Original tables unchanged: {report['legacy_tables_unchanged']}. Expanded tables unchanged during queries: {report['expanded_tables_unchanged_during_queries']}.",
              f"Live logical SHA-256: `{report['logical_sha256']}`.",
              'Cached replay matches live: ' + str(bool(replay and replay['logical_sha256'] == report['logical_sha256'])) + '; replay query calls: ' + str(replay['query_provider_attempts'] if replay else 'not run') + '.', '',
              'Scope is independently reviewed excerpts at the 21 November 2025 edition point, not complete articles or a broader history certificate. These exact-quote templates share provisions; multi-provision cases belong to several article families. Family macro scores are descriptive, not independent-sample confidence estimates. Ten unsupported-date cases share one coverage policy. Two ambiguous articles were excluded before scoring.', '',
              'A preserved 31-case development attempt stopped before any held-out scoring because an over-strict check rejected a numeric tie at unused ranks 76/77. The corrected check still requires exact top-16 selection and graph-expansion hashes plus a 1e-6 cosine-error bound; retrieval behavior is unchanged. See docs/expanded-development-audit.json and the original v1 code gate.', '',
              'This experiment does not establish answer correctness, citation support or a broad legal reasoning advantage. No retrieval tuning follows held-out inspection. Spec 006 remains unstarted.', '',
              'Run: `' + report['run_directory'] + '/report.json`. Approval: `docs/reviews/expanded-owner-2026-10-14.json`. Frozen implementation: `docs/expanded-implementation.json`.', '']
    (ROOT / 'docs/expanded-retrieval-results.md').write_text('\n'.join(lines))
    print(json.dumps({'wins': len(wins), 'losses': len(losses), 'ties': equal, 'report': 'docs/expanded-retrieval-results.md'}))


if __name__ == '__main__': main()
