#!/usr/bin/env python3
"""Consolidate existing measured results; no models, scoring changes or reruns."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    sources={}
    def read(name):
        p=ROOT/name;sources[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        return json.loads(p.read_text())
    def value(m):
        if m.get('pending'):
            return 'Pending judgment'
        if m['denominator']:
            assert abs(m['value']-m['numerator']/m['denominator'])<1e-12
            return f"{m['value']:.1%} ({m['numerator']}/{m['denominator']})"
        assert m['value'] is None
        return 'N/A'
    def table(headers,rows):
        return ['| '+' | '.join(headers)+' |','|'+'|'.join('---' for _ in headers)+'|']+['| '+' | '.join(str(x) for x in row)+' |' for row in rows]+['']
    first=read('results/flat-baseline-heldout.json');retry=read('results/flat-baseline-sequential-retry.json')
    original=read('results/graph-retrieval.json');expanded=read('results/expanded-retrieval.json')
    fresh=read('results/directed-fresh.json');audit=read('results/directed-numeric-audit.json')
    calibration=read('results/directed-retrieval-dev.json')
    generation_test=read('results/generation-test.json') if (ROOT/'results/generation-test.json').exists() else None
    generation_followup=read('results/generation-test-judge-followup.json') if (ROOT/'results/generation-test-judge-followup.json').exists() else None
    generation_followup_audit=read('results/generation-judge-followup-audit.json') if (ROOT/'results/generation-judge-followup-audit.json').exists() else None
    generation_v2=read('results/generation-test-judge-followup-v2.json') if (ROOT/'results/generation-test-judge-followup-v2.json').exists() else None
    generation_v2_approved=read('docs/reviews/generation-heldout-v2-owner.json') if (ROOT/'docs/reviews/generation-heldout-v2-owner.json').exists() else None
    generation_test_approved=(ROOT/'docs/reviews/generation-heldout-owner.json').exists()
    generation_approved=(ROOT/'docs/reviews/generation-calibration-owner.json').exists()
    generation=read('results/generation-dev.json') if (ROOT/'results/generation-dev.json').exists() else None
    labels={'flat_rag':'Flat RAG','no_retrieval':'Closed-book control','graph16':'Graph v1','flat16':'Plain flat','seed_only':'Three vector seeds only'}
    text=['# LexGraph-PK complete benchmark comparison','',
          'Generated from saved result files; no new model calls or benchmark reruns. Percentages include exact numerators/denominators. Compare approaches within the same panel: corpus, question set and metric change between panels.', '',
          'Answer accuracy is the baseline judge rubric (0/1/2 points per answer), normalized by maximum points; it is not the fraction of fully correct answers. Later retrieval experiments do not generate or judge answers. Their recall must not be described as answer accuracy.', '',
          'Evidence recall = required reviewed units retrieved / required units. All-required coverage = answerable cases with every required unit / answerable cases. Abstention cases are excluded from those denominators and reported separately. Citation support precision applies to assessed cited claims only; missing claims/failures are not proof of complete answers.', '',
          '## 1. Original answer benchmark — 43 held-out questions', '',
          'Bounded historical corpus; 37 indexed units, at most 14 active at a date. The first-run flat failures were eight embedding HTTP 429 responses; control had one generation HTTP 504. Sequential follow-up retries preserved original outputs and left one flat generation HTTP 504. Owner reviewed the required judgment samples and retry judgments.', '']
    answer_rows=[];answer_data=[]
    for phase,report in [('First run',first),('After sequential retries',retry)]:
        for system in ('flat_rag','no_retrieval'):
            metrics=report['systems'][system]['aggregate'] if phase=='First run' else report['systems'][system]['owner_reviewed_aggregate_after_retries']
            answer_rows.append([labels[system],phase,value(metrics['accuracy']),value(metrics['temporal']),value(metrics['retrieval_recall']),value(metrics['all_gold_recall']),metrics['failures']])
            answer_data.append({'system':system,'phase':phase,'metrics':metrics})
    text+=table(['Approach','Run','Answer accuracy','Temporal correctness','Evidence recall','All-required coverage','Failures'],answer_rows)
    text+=['Citation/abstention metrics for the same answer runs:', '']
    text+=table(['Approach/run','Citation resolves','Citation supplied','Citation date valid','Cited-claim support','Gold-claim citation completeness','Required abstention'],
                [[labels[r['system']]+' / '+r['phase']]+[value(r['metrics'][k]) for k in ('citation_resolution','citation_membership','citation_date','support_precision','citation_completeness','required_abstention')] for r in answer_data])
    text+=['Retry rows are conditional follow-ups, not a second independent benchmark. Closed-book control has no retrieved citations, so its citation/retrieval metrics are N/A. Citation precision 100% only concerns the assessed emitted citations/claims; completeness was 45.2% first-run and 50.0% after retries.', '',
           '## 2. Original retrieval-only panel — 43 held-out questions', '',
           'Same historical gold panel, later sequential retrieval run with no generation/judging. All 71 required units fit flat budget 16; failures from the earlier answer run must not be copied into this later retrieval run.', '']
    text+=table(['Approach','Budget cap','Evidence recall','All-required coverage','Retrieved-date validity','Required unknown coverage','Failures'],
                [[labels[s],3 if s=='seed_only' else 16]+[value(original['systems'][s]['splits']['test'][k]) for k in ('gold_unit_recall','all_required_recall','date_validity','required_unknown')]+[original['systems'][s]['splits']['test']['failures']] for s in ('graph16','flat16','seed_only')])
    text+=['Seed-only is a three-unit diagnostic; it is not an equal-final-budget comparison against 16-unit systems.', '',
           '## 3. Expanded edition-point panel — 168 held-out questions', '',
           '120 reviewed excerpts across 80 articles plus 14 reviewed references = 134 units. The held-out split covers 64 article families: 158 answerable cases and 10 unsupported-date cases. This is separate from the older historical panel.', '']
    expanded_rows=[]
    for b in (4,8,16):
        for s in ('graph','flat'):
            m=expanded['systems'][s+str(b)]['splits']['test']
            expanded_rows.append(['Graph v1' if s=='graph' else 'Plain flat',b]+[value(m[k]) for k in ('gold_unit_recall','all_required_recall')]+[f"{m['family_macro_gold_recall']:.1%}",value(m['date_validity']),value(m['required_unknown']),m['failures']])
    text+=table(['Approach','Budget','Evidence recall','All-required coverage','Family macro recall','Retrieved-date validity','Required unknown','Failures'],expanded_rows)
    text+=['Primary budget is 16; 4/8 are predefined sensitivity checks. No model-generated answer accuracy exists for these graph/flat retrieval rows.', '',
           '## 4. Fresh confirmation panel — 149 held-out questions', '',
           '100 newly reviewed excerpts from 90 unused article families. Combined corpus: 220 text units + 39 references = 259 units. There are 144 answerable cases and 5 unsupported-date cases. Retrieval/configuration was frozen after dev-only selection and before fresh question authoring.', '',
           'Routed flat has identical explicit article/clause parsing and dated lookup, without graph-link expansion. It isolates direct-routing gains from graph-specific benefit.', '']
    fresh_labels={'directed':'Directed graph v2','routed_flat':'Routed flat','plain_flat':'Plain flat','v1_graph':'Graph v1'}
    fresh_rows=[]
    for b in (4,8,16):
        for s,label in fresh_labels.items():
            m=fresh['systems'][s+str(b)]['splits']['test']
            fresh_rows.append([label,b]+[value(m[k]) for k in ('gold_unit_recall','all_required_recall')]+[f"{m['family_macro_gold_recall']:.1%}",value(m['date_validity']),value(m['required_unknown']),m['failures']])
    text+=table(['Approach','Budget','Evidence recall','All-required coverage','Family macro recall','Retrieved-date validity','Required unknown','Evaluation failures'],fresh_rows)
    text+=['These are frozen first-run scores. Zero provider requests failed. One local precision/order check (fresh/048) is counted as an evaluation failure for every approach/budget; do not relabel it as a provider failure.', '',
           'Primary-budget breakdown:', '']
    text+=table(['Question type']+list(fresh_labels.values()),
                [[kind]+[value(fresh['systems'][s+'16']['types'][kind]['test']['gold_unit_recall']) for s in fresh_labels] for kind in fresh['systems']['directed16']['types']])
    text+=['Four source-only reference cases are a small graph-specific sample. Unnamed queries use exact unique source phrases, not broad semantic legal reasoning. All panels have shared-provision/family dependence; macro averages are descriptive rather than independent-sample confidence intervals.', '',
           '## 5. Supplemental precision audit — not a new blind benchmark', '',
           'The original failure stays in section 4. A zero-call audit of unchanged native/reference retrieval found identical selected evidence sets and deterministic metrics for fresh/048 across all 12 system/budget outputs. The production CLI also retrieved its required evidence. These conditional aggregates replace only that diagnosed guard failure; no ranking/code/gold changed.', '']
    text+=table(['Approach','Conditional recall at 4','At 8','At 16','Conditional all-required at 16'],
                [[label]+[value(audit['conditional_aggregates'][s+str(b)]['splits']['test']['gold_unit_recall']) for b in (4,8,16)]+[value(audit['conditional_aggregates'][s+'16']['splits']['test']['all_required_recall'])] for s,label in fresh_labels.items()])
    text+=['## 6. Development/calibration runs — not held-out benchmarks', '']
    dev_data={};ledger=read('docs/reviews/baseline-calibration-owner.json')
    for system in ('flat_rag','no_retrieval'):
        paths=list((ROOT/ledger['dev_batch']/system).glob('*/report.json'))
        if len(paths)!=1:raise ValueError('Ambiguous baseline calibration report')
        dev_data[system]=read(str(paths[0].relative_to(ROOT)))['aggregate']
    text+=table(['Original 7-question dev approach','Answer accuracy','Temporal correctness','Evidence recall','Failures'],
                [[labels[s]]+[value(dev_data[s][k]) for k in ('accuracy','temporal','retrieval_recall')]+[dev_data[s]['failures']] for s in dev_data])
    for label,report,split in [('Original retrieval / 7 dev',original,'dev'),('Expanded retrieval / 41 dev',expanded,'dev'),('Directed follow-up / 41 dev',calibration,'dev')]:
        text+=['**'+label+'**','']
        text+=table(['Approach/configuration','Evidence recall','All-required coverage','Failures'],
                    [[s]+[value(v['splits'][split][k]) for k in ('gold_unit_recall','all_required_recall')]+[v['splits'][split]['failures']] for s,v in report['systems'].items()])
    text+=['Both directed candidates (reference-first/vector-first) are included above. Dev selection chose reference-first using family-macro all-required recall at 16, then macro recall, then its predefined tie break. Dev 100% is not held-out 100%.', '',
           ]
    if generation:
        text+=['## 7. Spec 006 development generation calibration — '+('owner approved' if generation_approved else 'human review pending'), '',
               'These are 35 development outputs over 14 approved dev questions across five system/panel combinations. They are not held-out answer scores or final Spec 006 acceptance; calibration approval is recorded separately from immutable original reports. Historical and edition-point contexts are separate. The same generation/verifier flow applies to all approaches within a panel.', '']
        text+=table(['Panel/approach','Dev cases','Released accuracy','Candidate accuracy','Released citation support','Citation completeness','Rejected claims','Failures'],
                    [[name,v['aggregate']['attempted'],value(v['aggregate']['accuracy']),value(v['candidate_aggregate']['accuracy']),value(v['aggregate']['support_precision']),value(v['aggregate']['citation_completeness']),v['verifier']['rejected_claims'],v['aggregate']['failures']] for name,v in generation['systems'].items()])
    if generation_test:
        text+=['## 8. Spec 006 held-out generation — '+('owner reviewed' if generation_test_approved else 'human judgment review pending'),'',
               'Historical43 graph v1/plain flat and fresh149 directed/routed/plain flat use the same frozen generation/verifier flow within their respective panels. These new answer runs are separate from the original flat RAG baseline and retrieval-only panels. Candidate metrics expose verifier filtering effects. Raw first-run scores remain unchanged by subsequent review.', '']
        text+=table(['Panel/approach','Cases','Released accuracy','Candidate accuracy','Cited-claim support','Citation completeness','Evidence recall','All-case judged date correctness','Rejected claims','Failures'],
                    [[name,v['aggregate']['attempted'],value(v['aggregate']['accuracy']),value(v['candidate_aggregate']['accuracy']),value(v['aggregate']['support_precision']),value(v['aggregate']['citation_completeness']),value(v['aggregate']['retrieval_recall']),value(v['all_case_judged_date_correctness']),v['verifier']['rejected_claims'],v['aggregate']['failures']] for name,v in generation_test['systems'].items()])
    if generation_followup:
        text+=['### Conditional judge follow-up — generated answers unchanged','',
               'One sequential follow-up attempt was allowed only for failed judge requests. This is a conditional completion of judgments, not a new independent benchmark or a generation retry. All original answers and pipeline failures remain unchanged; the first-run reports above retain their pending judgments. New decisions require owner review. Provider reliability differs across runs, so these rows do not isolate retrieval quality.', '']
        text+=table(['Panel/approach','Cases','Released accuracy','Candidate accuracy','Cited-claim support','Citation completeness','Evidence recall','Pipeline failures','Pending answer judgments'],
                    [[name,v['aggregate']['attempted'],value(v['aggregate']['accuracy']),value(v['candidate_aggregate']['accuracy']),value(v['aggregate']['support_precision']),value(v['aggregate']['citation_completeness']),value(v['aggregate']['retrieval_recall']),v['aggregate']['failures'],v['aggregate']['accuracy'].get('pending',0)] for name,v in generation_followup['systems'].items()])
    if generation_followup_audit:
        text+=['### Post-hoc shared-success diagnostic — conditional, not primary','',
               'Restrict each panel to the same cases where every compared system completed its answer pipeline and has a released-answer judgment. Selection uses availability only, never accuracy. This excludes 19 fresh cases and 14 historical cases, including provider failures and pending judgments. It is an exploratory reliability diagnostic chosen after observing provider faults, not a replacement for the complete fixed-denominator benchmark. It cannot establish statistical superiority or remove same-model judging bias.', '']
        text+=table(['Panel/approach','Shared cases','Answer accuracy','Cited-claim support','Citation completeness'],
                    [[name,panel['included_cases'],value(metrics['accuracy']),value(metrics['support_precision']),value(metrics['citation_completeness'])]
                     for panel in generation_followup_audit['shared_success_diagnostic'].values() for name,metrics in panel['systems'].items()])
    if generation_v2:
        text+=['### Two remaining judge retries — '+('owner reviewed' if generation_v2_approved else 'supplemental owner review pending'),'',
               'The owner approved the available judgments in the preceding pack and authorized retrying the two unavailable directed judgments. Two sequential requests completed them. No answer, support decision, retrieval result, successful judgment or pipeline failure was changed. These are separate conditional scores; supplemental review status is recorded separately. The preceding shared-success diagnostic remains the original 130-case analysis.', '']
        text+=table(['Panel/approach','Cases','Released accuracy','Cited-claim support','Citation completeness','Pipeline failures','Missing model judgments'],
                    [[name,v['aggregate']['attempted'],value(v['aggregate']['accuracy']),value(v['aggregate']['support_precision']),value(v['aggregate']['citation_completeness']),v['aggregate']['failures'],v['aggregate']['accuracy'].get('pending',0)] for name,v in generation_v2['systems'].items()])
    text+=[f"## {9 if generation_test else (8 if generation else 7)}. Reproducibility, unmeasured approaches and sources",'']
    replay_rows=[]
    for name,live in [('retrieval-replay',original),('expanded-retrieval-replay',expanded),('directed-fresh-replay',fresh)]:
        replay=read('results/'+name+'.json')
        assert replay['logical_sha256']==live['logical_sha256']
        calls=replay.get('query_provider_attempts',replay.get('provider_attempts'))
        assert calls==0
        replay_rows.append([name,'Exact logical hash match',calls])
    text+=table(['Cached replay','Result','Query provider calls'],replay_rows)
    graph=read('results/graph-query-eval.json')
    text += [f"Deterministic Graph API: {graph['passed']}/{graph['attempted']} query checks; {sum(x['passed'] for x in graph['relation_boundary_checks'])}/{len(graph['relation_boundary_checks'])} relation-boundary checks. These are functional correctness tests, not answer/retrieval benchmark accuracy.", '',
             'LEGAL-UQA: 619 acquired pairs remain quarantined and unscored. Spec 006 generation/verifier implementation and owner-approved dev calibration exist. Any completed new held-out generation scores appear separately above with review status; final acceptance requires the owner judgment review. No generation score may be inferred from retrieval recall. Billed monetary cost is not available in the saved reports.', '',
             'Sources (SHA-256 hashes are in the accompanying JSON):','']
    text += ['- ['+s+'](../'+s+')' for s in sources]
    result={'kind':'Consolidation of saved benchmark/calibration results; no new scores or model calls','source_sha256':sources,
            'answer_heldout':answer_data,'original_retrieval':original['systems'],'expanded_retrieval':expanded['systems'],
            'fresh_first_run':fresh['systems'],'fresh_conditional_numeric_audit':audit['conditional_aggregates'],
            'baseline_development':dev_data,'directed_development':calibration['systems'],
            'generation_development':generation['systems'] if generation else None,
            'generation_development_owner_approved':generation_approved,
            'generation_heldout':generation_test['systems'] if generation_test else None,
            'generation_heldout_conditional_judge_followup':generation_followup['systems'] if generation_followup else None,
            'generation_heldout_shared_success_diagnostic':generation_followup_audit['shared_success_diagnostic'] if generation_followup_audit else None,
            'generation_heldout_conditional_judge_followup_v2':generation_v2['systems'] if generation_v2 else None,
            'generation_heldout_v2_owner_reviewed':bool(generation_v2_approved),
            'generation_heldout_owner_reviewed':generation_test_approved,
            'limitations':['Different panels/corpora/metrics must not be pooled or compared as a single trend','Answer accuracy is normalized judge points; retrieval recall is evidence coverage','First-run failures remain primary; retries and numeric audit are explicitly conditional','LEGAL-UQA remains unscored; any new graph-generated answer runs and their review status are separate from retrieval panels']}
    (ROOT/'docs/benchmark-comparison.md').write_text('\n'.join(text)+'\n')
    (ROOT/'results/benchmark-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'markdown':'docs/benchmark-comparison.md','json':'results/benchmark-comparison.json','verified_source_files':len(sources),'new_model_calls':0}))


if __name__=='__main__':main()
