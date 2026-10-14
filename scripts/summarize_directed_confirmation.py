#!/usr/bin/env python3
"""Render frozen fresh retrieval scores and separate routing/graph effects."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def pct(metric):
    return f"{metric['numerator']}/{metric['denominator']} ({metric['value']:.1%})" if metric['value'] is not None else 'n/a'


def main():
    report=json.loads((ROOT/'results/directed-fresh.json').read_text())
    replay=json.loads((ROOT/'results/directed-fresh-replay.json').read_text())
    index=json.loads((ROOT/'eval/retrieval_v2/fresh-review-index.json').read_text())
    systems=report['systems'];labels={'directed':'Directed v2','routed_flat':'Routed flat','plain_flat':'Plain flat','v1_graph':'Graph v1'}
    lines=['# Fresh confirmation of directed retrieval','',
           'The owner approved new corpus wording, edition-point dates, all reference mappings and gold. Retrieval was frozen after development-only calibration and before fresh question authoring; no fresh-outcome tuning occurred.', '',
           f"Fresh questions: {index['question_count']} across {index['article_families']} previously unused article families. Combined corpus: 220 reviewed excerpts and 39 reference assertions (259 independent units). Older corpora, gold and reports are unchanged.", '',
           'The four systems receive identical documents, dates, query vectors and unique-evidence budgets. Routed flat uses identical explicit target parsing without graph expansion; graph v1 is the unchanged earlier traversal. New questions include named and unnamed phrase lookups, named/unnamed multi-provision requests, source-only references and unsupported coverage.', '',
           '| Budget | Directed v2 gold-unit recall | Routed flat | Plain flat | Graph v1 |', '|---:|---:|---:|---:|---:|']
    for budget in (4,8,16):
        lines.append('| '+str(budget)+' | '+' | '.join(pct(systems[f'{s}{budget}']['splits']['test']['gold_unit_recall']) for s in labels)+' |')
    lines += ['', 'Primary budget is 16; budgets4/8 are predefined sensitivity checks.', '',
              '| Primary all-required coverage | Directed v2 | Routed flat | Plain flat | Graph v1 |', '|---|---:|---:|---:|---:|',
              '| All answerable cases | '+' | '.join(pct(systems[s+'16']['splits']['test']['all_required_recall']) for s in labels)+' |', '',
              '| Question type at16 | Directed v2 gold recall | Routed flat | Plain flat | Graph v1 |', '|---|---:|---:|---:|---:|']
    for kind in sorted(systems['directed16']['types']):
        lines.append('| '+kind+' | '+' | '.join(pct(systems[s+'16']['types'][kind]['test']['gold_unit_recall']) for s in labels)+' |')
    lines += ['', '## Paired outcomes and limitations', '']
    for control in ('routed_flat','plain_flat','v1_graph'):
        eligible=[r for r in report['cases'] if r['scores']['directed16']['recall_denominator']]
        wins=[r['id'] for r in eligible if r['scores']['directed16']['recall_numerator']>r['scores'][control+'16']['recall_numerator']]
        losses=[r['id'] for r in eligible if r['scores']['directed16']['recall_numerator']<r['scores'][control+'16']['recall_numerator']]
        lines += [f"Against {labels[control]} at16: {len(wins)} wins, {len(losses)} losses, {len(eligible)-len(wins)-len(losses)} ties.",
                  'Win IDs: '+(', '.join(wins) or 'none')+'. Loss IDs: '+(', '.join(losses) or 'none')+'.','']
    lines += ['| Primary family macro | Directed v2 | Routed flat | Plain flat | Graph v1 |','|---|---:|---:|---:|---:|']
    for metric in ('family_macro_gold_recall','family_macro_all_required'):
        lines.append('| '+metric+' | '+' | '.join(f"{systems[s+'16']['splits']['test'][metric]:.1%}" for s in labels)+' |')
    audit=json.loads((ROOT/'results/directed-numeric-audit.json').read_text())
    lines += ['', '## Preserved precision-validation case', '',
              'The frozen first-run report includes fresh/048 as a local validation failure in every system: the exact-order check rejected near-tied Postgres/reference rankings. Maximum cosine distance difference was below 1e-6. No provider request failed.',
              'A separately recorded zero-call audit reran the unchanged retrievers on both saved Postgres and reference rankings. All 12 system/budget outputs have identical selected evidence sets and deterministic metrics. The cache-only production CLI also returns the required evidence successfully. This diagnoses an over-strict evaluation guard, not an invalid legal retrieval. The original first-run report and its failure remain unchanged.',
              'Supplemental conditional recall at16 (not a new blind benchmark): '+ '; '.join(labels[s]+' '+pct(audit['conditional_aggregates'][s+'16']['splits']['test']['gold_unit_recall']) for s in labels)+'.', '',
              'This is a retrieval stress panel. Unnamed queries contain unique exact source phrases; they are not broad semantic legal QA. Shared units/multi-family questions are dependent and macro scores are descriptive, not independent confidence estimates. Four reference-only cases are a small graph-specific sample; five unsupported variants share one policy. Scope is one reviewed edition point, not new historical or operational-force certification.', '',
              f"Fresh query provider attempts in the completed invocation: {report['query_provider_attempts']}. Document calls in that invocation: {report['document_provider_calls']}; previous content/config-matching document vectors were copied read-only for reuse. Generation/judge calls: zero. Failures: {systems['directed16']['all']['failures']}. Provider failures remain in every system's denominator; preparation attempts are separately audited if needed.",
              f"Reference checks passed for all cases: {all(r['parity'] for r in report['cases'])}. Both older databases unchanged: {report['old_databases_unchanged']}. Fresh DB unchanged during queries: {report['fresh_database_unchanged_during_queries']}.",
              f"Zero-call cached replay matches: {report['logical_sha256']==replay['logical_sha256']}; replay query/document calls: {replay['query_provider_attempts']}/{replay['document_provider_calls']}. Logical SHA-256: `{report['logical_sha256']}`.", '',
              'Plain-flat improvement can come from direct routing. Use the routed-flat comparison and the source-only reference stratum when attributing graph-specific benefit. No answer correctness or citation support claim follows; those remain Spec006 work.', '',
              'Live run: `'+report['run_directory']+'`. Fresh approval: `docs/reviews/directed-fresh-owner.json`. Pre-authoring retrieval freeze: `docs/directed-retrieval-implementation.json`; pre-run runner freeze: `docs/directed-confirmation-implementation.json`.', '']
    (ROOT/'docs/directed-fresh-results.md').write_text('\n'.join(lines))
    print(json.dumps({'report':'docs/directed-fresh-results.md','primary':{s:systems[s+'16']['splits']['test']['gold_unit_recall'] for s in labels}}))


if __name__=='__main__':main()
