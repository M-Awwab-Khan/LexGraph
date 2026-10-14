# Fresh confirmation of directed retrieval

The owner approved new corpus wording, edition-point dates, all reference mappings and gold. Retrieval was frozen after development-only calibration and before fresh question authoring; no fresh-outcome tuning occurred.

Fresh questions: 149 across 90 previously unused article families. Combined corpus: 220 reviewed excerpts and 39 reference assertions (259 independent units). Older corpora, gold and reports are unchanged.

The four systems receive identical documents, dates, query vectors and unique-evidence budgets. Routed flat uses identical explicit target parsing without graph expansion; graph v1 is the unchanged earlier traversal. New questions include named and unnamed phrase lookups, named/unnamed multi-provision requests, source-only references and unsupported coverage.

| Budget | Directed v2 gold-unit recall | Routed flat | Plain flat | Graph v1 |
|---:|---:|---:|---:|---:|
| 4 | 205/235 (87.2%) | 201/235 (85.5%) | 137/235 (58.3%) | 180/235 (76.6%) |
| 8 | 217/235 (92.3%) | 211/235 (89.8%) | 172/235 (73.2%) | 189/235 (80.4%) |
| 16 | 225/235 (95.7%) | 223/235 (94.9%) | 213/235 (90.6%) | 190/235 (80.9%) |

Primary budget is 16; budgets4/8 are predefined sensitivity checks.

| Primary all-required coverage | Directed v2 | Routed flat | Plain flat | Graph v1 |
|---|---:|---:|---:|---:|
| All answerable cases | 134/144 (93.1%) | 134/144 (93.1%) | 125/144 (86.8%) | 106/144 (73.6%) |

| Question type at16 | Directed v2 gold recall | Routed flat | Plain flat | Graph v1 |
|---|---:|---:|---:|---:|
| named-lookup | 50/50 (100.0%) | 50/50 (100.0%) | 49/50 (98.0%) | 48/50 (96.0%) |
| named-multi-provision | 60/60 (100.0%) | 60/60 (100.0%) | 53/60 (88.3%) | 47/60 (78.3%) |
| source-only-reference | 15/15 (100.0%) | 11/15 (73.3%) | 9/15 (60.0%) | 15/15 (100.0%) |
| unnamed-multi-provision | 54/60 (90.0%) | 55/60 (91.7%) | 55/60 (91.7%) | 39/60 (65.0%) |
| unnamed-phrase-lookup | 46/50 (92.0%) | 47/50 (94.0%) | 47/50 (94.0%) | 41/50 (82.0%) |
| unsupported | n/a | n/a | n/a | n/a |

## Paired outcomes and limitations

Against Routed flat at16: 2 wins, 2 losses, 140 ties.
Win IDs: fresh/101, fresh/102. Loss IDs: fresh/068, fresh/133.

Against Plain flat at16: 11 wins, 2 losses, 131 ties.
Win IDs: fresh/089, fresh/101, fresh/102, fresh/103, fresh/105, fresh/106, fresh/107, fresh/108, fresh/111, fresh/112, fresh/113. Loss IDs: fresh/068, fresh/133.

Against Graph v1 at16: 34 wins, 2 losses, 108 ties.
Win IDs: fresh/006, fresh/008, fresh/010, fresh/032, fresh/036, fresh/070, fresh/077, fresh/084, fresh/089, fresh/105, fresh/106, fresh/107, fresh/108, fresh/109, fresh/111, fresh/112, fresh/113, fresh/118, fresh/119, fresh/120, fresh/124, fresh/125, fresh/128, fresh/129, fresh/132, fresh/133, fresh/134, fresh/135, fresh/137, fresh/139, fresh/140, fresh/141, fresh/143, fresh/144. Loss IDs: fresh/014, fresh/068.

| Primary family macro | Directed v2 | Routed flat | Plain flat | Graph v1 |
|---|---:|---:|---:|---:|
| family_macro_gold_recall | 96.6% | 96.6% | 92.9% | 82.8% |
| family_macro_all_required | 93.2% | 93.8% | 87.1% | 71.5% |

## Preserved precision-validation case

The frozen first-run report includes fresh/048 as a local validation failure in every system: the exact-order check rejected near-tied Postgres/reference rankings. Maximum cosine distance difference was below 1e-6. No provider request failed.
A separately recorded zero-call audit reran the unchanged retrievers on both saved Postgres and reference rankings. All 12 system/budget outputs have identical selected evidence sets and deterministic metrics. The cache-only production CLI also returns the required evidence successfully. This diagnoses an over-strict evaluation guard, not an invalid legal retrieval. The original first-run report and its failure remain unchanged.
Supplemental conditional recall at16 (not a new blind benchmark): Directed v2 226/235 (96.2%); Routed flat 224/235 (95.3%); Plain flat 214/235 (91.1%); Graph v1 191/235 (81.3%).

This is a retrieval stress panel. Unnamed queries contain unique exact source phrases; they are not broad semantic legal QA. Shared units/multi-family questions are dependent and macro scores are descriptive, not independent confidence estimates. Four reference-only cases are a small graph-specific sample; five unsupported variants share one policy. Scope is one reviewed edition point, not new historical or operational-force certification.

Fresh query provider attempts in the completed invocation: 144. Document calls in that invocation: 125; previous content/config-matching document vectors were copied read-only for reuse. Generation/judge calls: zero. Failures: 1. Provider failures remain in every system's denominator; preparation attempts are separately audited if needed.
Reference checks passed for all cases: False. Both older databases unchanged: True. Fresh DB unchanged during queries: True.
Zero-call cached replay matches: True; replay query/document calls: 0/0. Logical SHA-256: `a64a1bf7cf9bf1575185e7df1236e0b8c929587260c630bd155911f17dbe81b0`.

Plain-flat improvement can come from direct routing. Use the routed-flat comparison and the source-only reference stratum when attributing graph-specific benefit. No answer correctness or citation support claim follows; those remain Spec006 work.

Live run: `results/runs/directed-fresh-20261014T112053Z-c4d6a27c`. Fresh approval: `docs/reviews/directed-fresh-owner.json`. Pre-authoring retrieval freeze: `docs/directed-retrieval-implementation.json`; pre-run runner freeze: `docs/directed-confirmation-implementation.json`.
