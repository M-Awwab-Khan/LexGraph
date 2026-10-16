# LexGraph-PK complete benchmark comparison

Generated from saved result files; no new model calls or benchmark reruns. Percentages include exact numerators/denominators. Compare approaches within the same panel: corpus, question set and metric change between panels.

Answer accuracy is the baseline judge rubric (0/1/2 points per answer), normalized by maximum points; it is not the fraction of fully correct answers. Later retrieval experiments do not generate or judge answers. Their recall must not be described as answer accuracy.

Evidence recall = required reviewed units retrieved / required units. All-required coverage = answerable cases with every required unit / answerable cases. Abstention cases are excluded from those denominators and reported separately. Citation support precision applies to assessed cited claims only; missing claims/failures are not proof of complete answers.

## 1. Original answer benchmark — 43 held-out questions

Bounded historical corpus; 37 indexed units, at most 14 active at a date. The first-run flat failures were eight embedding HTTP 429 responses; control had one generation HTTP 504. Sequential follow-up retries preserved original outputs and left one flat generation HTTP 504. Owner reviewed the required judgment samples and retry judgments.

| Approach | Run | Answer accuracy | Temporal correctness | Evidence recall | All-required coverage | Failures |
|---|---|---|---|---|---|---|
| Flat RAG | First run | 67.4% (58/86) | 67.4% (29/43) | 85.9% (61/71) | 83.3% (35/42) | 8 |
| Closed-book control | First run | 11.6% (10/86) | 11.6% (5/43) | N/A | N/A | 1 |
| Flat RAG | After sequential retries | 81.4% (70/86) | 81.4% (35/43) | 100.0% (71/71) | 100.0% (42/42) | 1 |
| Closed-book control | After sequential retries | 11.6% (10/86) | 11.6% (5/43) | N/A | N/A | 0 |

Citation/abstention metrics for the same answer runs:

| Approach/run | Citation resolves | Citation supplied | Citation date valid | Cited-claim support | Gold-claim citation completeness | Required abstention |
|---|---|---|---|---|---|---|
| Flat RAG / First run | 100.0% (60/60) | 100.0% (60/60) | 100.0% (60/60) | 100.0% (47/47) | 45.2% (19/42) | 0.0% (0/1) |
| Closed-book control / First run | N/A | N/A | N/A | N/A | N/A | 100.0% (1/1) |
| Flat RAG / After sequential retries | 100.0% (71/71) | 100.0% (71/71) | 100.0% (71/71) | 100.0% (58/58) | 50.0% (21/42) | 100.0% (1/1) |
| Closed-book control / After sequential retries | N/A | N/A | N/A | N/A | N/A | 100.0% (1/1) |

Retry rows are conditional follow-ups, not a second independent benchmark. Closed-book control has no retrieved citations, so its citation/retrieval metrics are N/A. Citation precision 100% only concerns the assessed emitted citations/claims; completeness was 45.2% first-run and 50.0% after retries.

## 2. Original retrieval-only panel — 43 held-out questions

Same historical gold panel, later sequential retrieval run with no generation/judging. All 71 required units fit flat budget 16; failures from the earlier answer run must not be copied into this later retrieval run.

| Approach | Budget cap | Evidence recall | All-required coverage | Retrieved-date validity | Required unknown coverage | Failures |
|---|---|---|---|---|---|---|
| Graph v1 | 16 | 97.2% (69/71) | 95.2% (40/42) | 100.0% (395/395) | 100.0% (1/1) | 0 |
| Plain flat | 16 | 100.0% (71/71) | 100.0% (42/42) | 100.0% (426/426) | 100.0% (1/1) | 0 |
| Three vector seeds only | 3 | 80.3% (57/71) | 73.8% (31/42) | 100.0% (122/122) | 100.0% (1/1) | 0 |

Seed-only is a three-unit diagnostic; it is not an equal-final-budget comparison against 16-unit systems.

## 3. Expanded edition-point panel — 168 held-out questions

120 reviewed excerpts across 80 articles plus 14 reviewed references = 134 units. The held-out split covers 64 article families: 158 answerable cases and 10 unsupported-date cases. This is separate from the older historical panel.

| Approach | Budget | Evidence recall | All-required coverage | Family macro recall | Retrieved-date validity | Required unknown | Failures |
|---|---|---|---|---|---|---|---|
| Graph v1 | 4 | 86.7% (248/286) | 77.8% (123/158) | 85.0% | 100.0% (619/619) | 100.0% (10/10) | 0 |
| Plain flat | 4 | 47.6% (136/286) | 46.2% (73/158) | 48.7% | 100.0% (632/632) | 100.0% (10/10) | 0 |
| Graph v1 | 8 | 88.1% (252/286) | 80.4% (127/158) | 85.5% | 100.0% (984/984) | 100.0% (10/10) | 0 |
| Plain flat | 8 | 72.7% (208/286) | 68.4% (108/158) | 75.5% | 100.0% (1264/1264) | 100.0% (10/10) | 0 |
| Graph v1 | 16 | 89.9% (257/286) | 82.9% (131/158) | 87.3% | 100.0% (1375/1375) | 100.0% (10/10) | 0 |
| Plain flat | 16 | 97.2% (278/286) | 94.9% (150/158) | 97.2% | 100.0% (2528/2528) | 100.0% (10/10) | 0 |

Primary budget is 16; 4/8 are predefined sensitivity checks. No model-generated answer accuracy exists for these graph/flat retrieval rows.

## 4. Fresh confirmation panel — 149 held-out questions

100 newly reviewed excerpts from 90 unused article families. Combined corpus: 220 text units + 39 references = 259 units. There are 144 answerable cases and 5 unsupported-date cases. Retrieval/configuration was frozen after dev-only selection and before fresh question authoring.

Routed flat has identical explicit article/clause parsing and dated lookup, without graph-link expansion. It isolates direct-routing gains from graph-specific benefit.

| Approach | Budget | Evidence recall | All-required coverage | Family macro recall | Retrieved-date validity | Required unknown | Evaluation failures |
|---|---|---|---|---|---|---|---|
| Directed graph v2 | 4 | 87.2% (205/235) | 82.6% (119/144) | 88.4% | 100.0% (572/572) | 100.0% (5/5) | 1 |
| Routed flat | 4 | 85.5% (201/235) | 81.2% (117/144) | 88.3% | 100.0% (572/572) | 100.0% (5/5) | 1 |
| Plain flat | 4 | 58.3% (137/235) | 59.0% (85/144) | 67.0% | 100.0% (572/572) | 100.0% (5/5) | 1 |
| Graph v1 | 4 | 76.6% (180/235) | 69.4% (100/144) | 81.0% | 100.0% (557/557) | 100.0% (5/5) | 1 |
| Directed graph v2 | 8 | 92.3% (217/235) | 88.9% (128/144) | 94.2% | 100.0% (1144/1144) | 100.0% (5/5) | 1 |
| Routed flat | 8 | 89.8% (211/235) | 86.1% (124/144) | 92.9% | 100.0% (1144/1144) | 100.0% (5/5) | 1 |
| Plain flat | 8 | 73.2% (172/235) | 71.5% (103/144) | 79.7% | 100.0% (1144/1144) | 100.0% (5/5) | 1 |
| Graph v1 | 8 | 80.4% (189/235) | 72.9% (105/144) | 82.6% | 100.0% (920/920) | 100.0% (5/5) | 1 |
| Directed graph v2 | 16 | 95.7% (225/235) | 93.1% (134/144) | 96.6% | 100.0% (2288/2288) | 100.0% (5/5) | 1 |
| Routed flat | 16 | 94.9% (223/235) | 93.1% (134/144) | 96.6% | 100.0% (2288/2288) | 100.0% (5/5) | 1 |
| Plain flat | 16 | 90.6% (213/235) | 86.8% (125/144) | 92.9% | 100.0% (2288/2288) | 100.0% (5/5) | 1 |
| Graph v1 | 16 | 80.9% (190/235) | 73.6% (106/144) | 82.8% | 100.0% (1257/1257) | 100.0% (5/5) | 1 |

These are frozen first-run scores. Zero provider requests failed. One local precision/order check (fresh/048) is counted as an evaluation failure for every approach/budget; do not relabel it as a provider failure.

Primary-budget breakdown:

| Question type | Directed graph v2 | Routed flat | Plain flat | Graph v1 |
|---|---|---|---|---|
| named-lookup | 100.0% (50/50) | 100.0% (50/50) | 98.0% (49/50) | 96.0% (48/50) |
| named-multi-provision | 100.0% (60/60) | 100.0% (60/60) | 88.3% (53/60) | 78.3% (47/60) |
| source-only-reference | 100.0% (15/15) | 73.3% (11/15) | 60.0% (9/15) | 100.0% (15/15) |
| unnamed-multi-provision | 90.0% (54/60) | 91.7% (55/60) | 91.7% (55/60) | 65.0% (39/60) |
| unnamed-phrase-lookup | 92.0% (46/50) | 94.0% (47/50) | 94.0% (47/50) | 82.0% (41/50) |
| unsupported | N/A | N/A | N/A | N/A |

Four source-only reference cases are a small graph-specific sample. Unnamed queries use exact unique source phrases, not broad semantic legal reasoning. All panels have shared-provision/family dependence; macro averages are descriptive rather than independent-sample confidence intervals.

## 5. Supplemental precision audit — not a new blind benchmark

The original failure stays in section 4. A zero-call audit of unchanged native/reference retrieval found identical selected evidence sets and deterministic metrics for fresh/048 across all 12 system/budget outputs. The production CLI also retrieved its required evidence. These conditional aggregates replace only that diagnosed guard failure; no ranking/code/gold changed.

| Approach | Conditional recall at 4 | At 8 | At 16 | Conditional all-required at 16 |
|---|---|---|---|---|
| Directed graph v2 | 87.7% (206/235) | 92.8% (218/235) | 96.2% (226/235) | 93.8% (135/144) |
| Routed flat | 86.0% (202/235) | 90.2% (212/235) | 95.3% (224/235) | 93.8% (135/144) |
| Plain flat | 58.7% (138/235) | 73.6% (173/235) | 91.1% (214/235) | 87.5% (126/144) |
| Graph v1 | 77.0% (181/235) | 80.9% (190/235) | 81.3% (191/235) | 74.3% (107/144) |

## 6. Development/calibration runs — not held-out benchmarks

| Original 7-question dev approach | Answer accuracy | Temporal correctness | Evidence recall | Failures |
|---|---|---|---|---|
| Flat RAG | 100.0% (14/14) | 100.0% (7/7) | 100.0% (4/4) | 0 |
| Closed-book control | 57.1% (8/14) | 71.4% (5/7) | N/A | 0 |

**Original retrieval / 7 dev**

| Approach/configuration | Evidence recall | All-required coverage | Failures |
|---|---|---|---|
| graph16 | 100.0% (4/4) | 100.0% (4/4) | 0 |
| flat16 | 100.0% (4/4) | 100.0% (4/4) | 0 |
| seed_only | 100.0% (4/4) | 100.0% (4/4) | 0 |

**Expanded retrieval / 41 dev**

| Approach/configuration | Evidence recall | All-required coverage | Failures |
|---|---|---|---|
| graph4 | 88.7% (63/71) | 82.9% (34/41) | 0 |
| graph8 | 88.7% (63/71) | 82.9% (34/41) | 0 |
| graph16 | 90.1% (64/71) | 82.9% (34/41) | 0 |
| flat4 | 46.5% (33/71) | 43.9% (18/41) | 0 |
| flat8 | 83.1% (59/71) | 80.5% (33/41) | 0 |
| flat16 | 97.2% (69/71) | 95.1% (39/41) | 0 |

**Directed follow-up / 41 dev**

| Approach/configuration | Evidence recall | All-required coverage | Failures |
|---|---|---|---|
| v1_4 | 88.7% (63/71) | 82.9% (34/41) | 0 |
| flat_4 | 46.5% (33/71) | 43.9% (18/41) | 0 |
| reference_first_4 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| vector_first_4 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| routed_flat_4 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| v1_8 | 88.7% (63/71) | 82.9% (34/41) | 0 |
| flat_8 | 83.1% (59/71) | 80.5% (33/41) | 0 |
| reference_first_8 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| vector_first_8 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| routed_flat_8 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| v1_16 | 90.1% (64/71) | 82.9% (34/41) | 0 |
| flat_16 | 97.2% (69/71) | 95.1% (39/41) | 0 |
| reference_first_16 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| vector_first_16 | 100.0% (71/71) | 100.0% (41/41) | 0 |
| routed_flat_16 | 100.0% (71/71) | 100.0% (41/41) | 0 |

Both directed candidates (reference-first/vector-first) are included above. Dev selection chose reference-first using family-macro all-required recall at 16, then macro recall, then its predefined tie break. Dev 100% is not held-out 100%.

## 7. Spec 006 development generation calibration — owner approved

These are 35 development outputs over 14 approved dev questions across five system/panel combinations. They are not held-out answer scores or final Spec 006 acceptance; calibration approval is recorded separately from immutable original reports. Historical and edition-point contexts are separate. The same generation/verifier flow applies to all approaches within a panel.

| Panel/approach | Dev cases | Released accuracy | Candidate accuracy | Released citation support | Citation completeness | Rejected claims | Failures |
|---|---|---|---|---|---|---|---|
| historical/graph_v1 | 7 | 100.0% (14/14) | 100.0% (14/14) | 100.0% (7/7) | 100.0% (4/4) | 0 | 0 |
| historical/plain_flat | 7 | 100.0% (14/14) | 100.0% (14/14) | 100.0% (6/6) | 100.0% (4/4) | 0 | 0 |
| expanded/directed | 7 | 100.0% (14/14) | 100.0% (14/14) | 100.0% (15/15) | 100.0% (15/15) | 0 | 0 |
| expanded/routed_flat | 7 | 100.0% (14/14) | 100.0% (14/14) | 100.0% (14/14) | 93.3% (14/15) | 1 | 0 |
| expanded/plain_flat | 7 | 85.7% (12/14) | 85.7% (12/14) | 100.0% (12/12) | 80.0% (12/15) | 0 | 0 |

## 8. Spec 006 held-out generation — owner reviewed

Historical43 graph v1/plain flat and fresh149 directed/routed/plain flat use the same frozen generation/verifier flow within their respective panels. These new answer runs are separate from the original flat RAG baseline and retrieval-only panels. Candidate metrics expose verifier filtering effects. Raw first-run scores remain unchanged by subsequent review.

| Panel/approach | Cases | Released accuracy | Candidate accuracy | Cited-claim support | Citation completeness | Evidence recall | All-case judged date correctness | Rejected claims | Failures |
|---|---|---|---|---|---|---|---|---|---|
| historical/graph_v1 | 43 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 97.2% (69/71) | Pending judgment | 11 | 8 |
| historical/plain_flat | 43 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 100.0% (71/71) | Pending judgment | 12 | 7 |
| fresh/directed | 149 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 96.2% (226/235) | Pending judgment | 13 | 15 |
| fresh/routed_flat | 149 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 95.3% (224/235) | Pending judgment | 11 | 2 |
| fresh/plain_flat | 149 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 91.1% (214/235) | Pending judgment | 8 | 1 |

### Conditional judge follow-up — generated answers unchanged

One sequential follow-up attempt was allowed only for failed judge requests. This is a conditional completion of judgments, not a new independent benchmark or a generation retry. All original answers and pipeline failures remain unchanged; the first-run reports above retain their pending judgments. New decisions require owner review. Provider reliability differs across runs, so these rows do not isolate retrieval quality.

| Panel/approach | Cases | Released accuracy | Candidate accuracy | Cited-claim support | Citation completeness | Evidence recall | Pipeline failures | Pending answer judgments |
|---|---|---|---|---|---|---|---|---|
| historical/graph_v1 | 43 | 69.8% (60/86) | 81.4% (70/86) | 100.0% (59/59) | 59.5% (25/42) | 97.2% (69/71) | 8 | 0 |
| historical/plain_flat | 43 | 75.6% (65/86) | 88.4% (76/86) | 100.0% (62/62) | 61.9% (26/42) | 100.0% (71/71) | 7 | 0 |
| fresh/directed | 149 | Pending judgment | Pending judgment | Pending judgment | Pending judgment | 96.2% (226/235) | 15 | 2 |
| fresh/routed_flat | 149 | 90.6% (270/298) | 92.6% (276/298) | 100.0% (230/230) | 87.2% (205/235) | 95.3% (224/235) | 2 | 0 |
| fresh/plain_flat | 149 | 85.6% (255/298) | 86.2% (257/298) | 100.0% (209/209) | 77.4% (182/235) | 91.1% (214/235) | 1 | 0 |

### Post-hoc shared-success diagnostic — conditional, not primary

Restrict each panel to the same cases where every compared system completed its answer pipeline and has a released-answer judgment. Selection uses availability only, never accuracy. This excludes 19 fresh cases and 14 historical cases, including provider failures and pending judgments. It is an exploratory reliability diagnostic chosen after observing provider faults, not a replacement for the complete fixed-denominator benchmark. It cannot establish statistical superiority or remove same-model judging bias.

| Panel/approach | Shared cases | Answer accuracy | Cited-claim support | Citation completeness |
|---|---|---|---|---|
| historical/graph_v1 | 29 | 89.7% (52/58) | 100.0% (50/50) | 75.0% (21/28) |
| historical/plain_flat | 29 | 87.9% (51/58) | 100.0% (46/46) | 71.4% (20/28) |
| fresh/directed | 130 | 90.8% (236/260) | 100.0% (197/197) | 87.9% (175/199) |
| fresh/routed_flat | 130 | 92.7% (241/260) | 100.0% (197/197) | 87.9% (175/199) |
| fresh/plain_flat | 130 | 88.1% (229/260) | 100.0% (187/187) | 81.4% (162/199) |

### Two remaining judge retries — owner reviewed

The owner approved the available judgments in the preceding pack and authorized retrying the two unavailable directed judgments. Two sequential requests completed them. No answer, support decision, retrieval result, successful judgment or pipeline failure was changed. These are separate conditional scores; supplemental review status is recorded separately. The preceding shared-success diagnostic remains the original 130-case analysis.

| Panel/approach | Cases | Released accuracy | Cited-claim support | Citation completeness | Pipeline failures | Missing model judgments |
|---|---|---|---|---|---|---|
| historical/graph_v1 | 43 | 69.8% (60/86) | 100.0% (59/59) | 59.5% (25/42) | 8 | 0 |
| historical/plain_flat | 43 | 75.6% (65/86) | 100.0% (62/62) | 61.9% (26/42) | 7 | 0 |
| fresh/directed | 149 | 81.5% (243/298) | 100.0% (206/206) | 78.3% (184/235) | 15 | 0 |
| fresh/routed_flat | 149 | 90.6% (270/298) | 100.0% (230/230) | 87.2% (205/235) | 2 | 0 |
| fresh/plain_flat | 149 | 85.6% (255/298) | 100.0% (209/209) | 77.4% (182/235) | 1 | 0 |

## 9. Reproducibility, unmeasured approaches and sources

| Cached replay | Result | Query provider calls |
|---|---|---|
| retrieval-replay | Exact logical hash match | 0 |
| expanded-retrieval-replay | Exact logical hash match | 0 |
| directed-fresh-replay | Exact logical hash match | 0 |

Deterministic Graph API: 85/85 query checks; 36/36 relation-boundary checks. These are functional correctness tests, not answer/retrieval benchmark accuracy.

LEGAL-UQA: 619 acquired pairs remain quarantined and unscored. Spec 006 generation/verifier implementation and owner-approved dev calibration exist. Any completed new held-out generation scores appear separately above with review status; final acceptance requires the owner judgment review. No generation score may be inferred from retrieval recall. Billed monetary cost is not available in the saved reports.

Sources (SHA-256 hashes are in the accompanying JSON):

- [results/flat-baseline-heldout.json](../results/flat-baseline-heldout.json)
- [results/flat-baseline-sequential-retry.json](../results/flat-baseline-sequential-retry.json)
- [results/graph-retrieval.json](../results/graph-retrieval.json)
- [results/expanded-retrieval.json](../results/expanded-retrieval.json)
- [results/directed-fresh.json](../results/directed-fresh.json)
- [results/directed-numeric-audit.json](../results/directed-numeric-audit.json)
- [results/directed-retrieval-dev.json](../results/directed-retrieval-dev.json)
- [results/generation-test.json](../results/generation-test.json)
- [results/generation-test-judge-followup.json](../results/generation-test-judge-followup.json)
- [results/generation-judge-followup-audit.json](../results/generation-judge-followup-audit.json)
- [results/generation-test-judge-followup-v2.json](../results/generation-test-judge-followup-v2.json)
- [docs/reviews/generation-heldout-v2-owner.json](../docs/reviews/generation-heldout-v2-owner.json)
- [results/generation-dev.json](../results/generation-dev.json)
- [docs/reviews/baseline-calibration-owner.json](../docs/reviews/baseline-calibration-owner.json)
- [results/runs/baseline-dev-20261011T164305Z-32a7416f/flat_rag/20261011T164421Z-9611b461/report.json](../results/runs/baseline-dev-20261011T164305Z-32a7416f/flat_rag/20261011T164421Z-9611b461/report.json)
- [results/runs/baseline-dev-20261011T164305Z-32a7416f/no_retrieval/20261011T164538Z-9a959776/report.json](../results/runs/baseline-dev-20261011T164305Z-32a7416f/no_retrieval/20261011T164538Z-9a959776/report.json)
- [results/retrieval-replay.json](../results/retrieval-replay.json)
- [results/expanded-retrieval-replay.json](../results/expanded-retrieval-replay.json)
- [results/directed-fresh-replay.json](../results/directed-fresh-replay.json)
- [results/graph-query-eval.json](../results/graph-query-eval.json)
