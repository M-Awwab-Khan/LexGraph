# Expanded retrieval evaluation

Owner approved the new corpus, edition-point dates, reference mappings and gold on 14 October 2026. This panel measures evidence retrieval; no answers were generated or judged.

Corpus: 120 reviewed text units across 80 articles, plus 14 reviewed reference assertions. New questions: 168 held-out / 41 dev. The older 43-question historical panel remains unchanged.

Both systems use the same documents, dates, query vectors and unique-unit budgets. Graph uses three provision seeds, two hops and at most 64 visited nodes. Settings were frozen before the run.

| Budget | Graph held-out gold-unit recall | Flat held-out gold-unit recall | Graph all-required cases | Flat all-required cases |
|---:|---:|---:|---:|---:|
| 4 | 248/286 (86.7%) | 136/286 (47.6%) | 123/158 (77.8%) | 73/158 (46.2%) |
| 8 | 252/286 (88.1%) | 208/286 (72.7%) | 127/158 (80.4%) | 108/158 (68.4%) |
| 16 | 257/286 (89.9%) | 278/286 (97.2%) | 131/158 (82.9%) | 150/158 (94.9%) |

Primary comparison: budget 16. Budgets 4 and 8 are predefined sensitivity checks.

| Held-out question type | Graph16 gold-unit recall | Flat16 gold-unit recall | Graph16 all-required | Flat16 all-required |
|---|---:|---:|---:|---:|
| explicit-reference | 42/42 (100.0%) | 41/42 (97.6%) | 14/14 (100.0%) | 13/14 (92.9%) |
| lookup | 93/94 (98.9%) | 93/94 (98.9%) | 93/94 (98.9%) | 93/94 (98.9%) |
| multi-provision | 122/150 (81.3%) | 144/150 (96.0%) | 24/50 (48.0%) | 44/50 (88.0%) |
| unsupported | n/a | n/a | n/a | n/a |

Paired held-out evidence recall at budget 16: graph wins 1, losses 22, ties 135. Unsupported cases are excluded from this paired recall count.

Graph win IDs: expanded/122

Graph loss IDs: expanded/151, expanded/154, expanded/156, expanded/158, expanded/159, expanded/160, expanded/163, expanded/164, expanded/166, expanded/168, expanded/169, expanded/170, expanded/172, expanded/177, expanded/178, expanded/179, expanded/184, expanded/185, expanded/192, expanded/196, expanded/198, expanded/199

| Primary held-out aggregate | Graph16 | Flat16 |
|---|---:|---:|
| family_macro_gold_recall | 87.3% | 97.2% |
| family_macro_all_required | 72.6% | 93.2% |
| failures | 0 | 0 |
| article_family_count | 64 | 64 |
| max_evidence_units | 16 | 16 |
| date_validity | 1375/1375 (100.0%) | 2528/2528 (100.0%) |
| required_unknown | 10/10 (100.0%) | 10/10 (100.0%) |

## Reproducibility and limitations

Document acquisition: 134 successful vectors in 135 attempts, including 1 read timeout before query scoring and an explicit resume reusing the 120 saved vectors. The successful benchmark invocation made 0 document calls. Query provider attempts: 168; generation/judge calls: zero. Query failures remain in denominators; document preparation failures are separately recorded in docs/expanded-acquisition.json.
Selected-evidence and numeric-distance reference checks: True. Unused numerically tied tail swaps: 3 cases. Original tables unchanged: True. Expanded tables unchanged during queries: True.
Live logical SHA-256: `3717875ccf427706f253811abe22193da3b322c8f2579185909116587c3f802b`.
Cached replay matches live: True; replay query calls: 0.

Scope is independently reviewed excerpts at the 21 November 2025 edition point, not complete articles or a broader history certificate. These exact-quote templates share provisions; multi-provision cases belong to several article families. Family macro scores are descriptive, not independent-sample confidence estimates. Ten unsupported-date cases share one coverage policy. Two ambiguous articles were excluded before scoring.

A preserved 31-case development attempt stopped before any held-out scoring because an over-strict check rejected a numeric tie at unused ranks 76/77. The corrected check still requires exact top-16 selection and graph-expansion hashes plus a 1e-6 cosine-error bound; retrieval behavior is unchanged. See docs/expanded-development-audit.json and the original v1 code gate.

This experiment does not establish answer correctness, citation support or a broad legal reasoning advantage. No retrieval tuning follows held-out inspection. Spec 006 remains unstarted.

Run: `results/runs/expanded-retrieval-20261014T010733Z-dd249333/report.json`. Approval: `docs/reviews/expanded-owner-2026-10-14.json`. Frozen implementation: `docs/expanded-implementation.json`.
