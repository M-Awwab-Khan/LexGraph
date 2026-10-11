# Feature Specification: Evaluation set and harness

**Feature Branch:** `002-evaluation`
**Created:** 2026-10-10
**Status:** Offline implementation accepted; 50 original gold cases owner-approved; real comparisons pending
**Input:** Handoff, constitution 1.0.0, source/reconstruction spike and approved Spec 001.

## User Scenarios & Testing

### User Story 1 — Audit benchmark import (P1)

As an evaluator, I can reproduce a LEGAL-UQA import and see each question's
article context, source edition and temporal limitations before scoring systems.

**Independent test:** normalize a pinned dataset snapshot and validate its
provenance, schema, row counts, language mapping, context alignment and date policy.

**Acceptance scenarios:**
1. Raw dataset bytes, upstream URL/revision, license and SHA-256 are recorded.
   Source rows retain their original ID, both languages and context; English is
   the v1 evaluation language. Missing fields are reported, not invented.
2. The paper describes 619 pairs. Import checks the acquired distribution's
   actual count, duplicates and missing rows; deviations block final acceptance
   until explained. No assumption that the artifact has already been downloaded.
3. A question with unknown source-edition date is labeled date-unknown; its
   context is not silently treated as current 2025/2026 constitutional text.
   Every executable test has an explicit reviewed `as_of`; unresolved edition
   mappings are quarantined and excluded from temporal scoring with counts.

### User Story 2 — Review original temporal and multi-hop gold (P1)

As the owner, I can approve 40–60 original questions with exact evidence, dates,
node IDs and gold answers, and reject questions requiring unsourced legal judgment.

**Independent test:** validate a frozen reviewed gold set against Spec 001's
accepted graph/coverage manifest, without running a language model.

**Acceptance scenarios:**
1. Propose 50 original questions: 20 primarily temporal, 15 primarily multi-hop,
   15 primarily Schedule-exemption. Secondary tags may overlap; every question
   uses approved evidence and has a reviewed explicit query date.
2. Each original question carries gold answer, claim-level supporting evidence,
   required citation node IDs, `as_of`, rationale, type, source hashes and owner
   review. Questions needing legal judgment are flagged, awaiting sign-off.
3. Article 175/First Schedule temporal cases test the different 2015 and 2017
   entries, retrospective effect and expiry; 2019/current answers do not retain
   the expired proviso merely because HTML displays it.
4. Early 1973/1985 or emergency questions outside approved coverage test explicit
   abstention, or remain review candidates; they are not secretly answered by
   extrapolating the earliest available text.
5. Original IDs are stable; `spike:` candidate IDs cannot be gold graph IDs.

### User Story 3 — Compare systems with an auditable report (P2)

As an evaluator, I can run the same frozen cases through no-retrieval, flat RAG
and LexGraph adapters and inspect metrics, failures and costs by question type.

**Independent test:** run fixture adapters with known correct/incorrect answers,
unsupported or wrong-date citations, empty evidence, crashes and refusals.

**Acceptance scenarios:**
1. Every adapter receives the same question/date and emits a common answer record.
   Flat RAG exposes chunk IDs and their source/date mapping; LexGraph exposes node
   IDs, supplied evidence and validity. Model/provider configs are pinned per run.
2. No-retrieval is an isolated research control explicitly requested by the
   handoff. It is never available as an application answer path; production
   evidence-only constraints remain binding. Unavailable citation/retrieval
   metrics are reported N/A with a reason, never inflated to perfect scores.
3. Deterministic checks reject fabricated IDs, citations not supplied to the
   model, wrong-date versions, unknown coverage and unresolved references.
   Claim support is evaluated separately; ID validity alone is not faithfulness.
4. A report stores all outputs, evidence, verifier flags, per-item scores,
   failures, denominators, versions, prompts, seed where available, duration,
   token usage and costs. Model calls require owner provider/budget selection.

## Edge Cases

Unknown benchmark edition; bilingual duplicates; context mismatch with current
text; reused Schedule item numbers; unreviewed gold; partial dates; legal judgment;
multiple supporting nodes; correct answer with false citation; valid citation with
unsupported claim; refused answer to a covered question; unsupported question;
zero denominator; adapter crash/timeouts; missing retrieval in control; chunk/node
mapping ambiguity; retroactive changes; future dates outside source coverage.

## Requirements

- **FR-001:** Acquire LEGAL-UQA from an author-associated public distribution
  linked by the paper, pin revision/license/hash, and retain raw provenance.
  [Paper](https://arxiv.org/abs/2410.13013) title and 619-pair description were
  verified on 2026-10-10; pinned distribution and license metadata now acquired (docs/legal-uqa-manifest.json).
- **FR-002:** Normalize into one explicit question schema: ID, source dataset and
  row ID, English question/answer/context, original Urdu fields, primary/secondary
  tags, `as_of`, date basis, gold citations/claims, review status, legal-judgment
  flag, coverage requirement, source hashes and split. No automatic current-date
  substitution for benchmark rows with unknown historical context.
- **FR-003:** Author 40–60 original questions, target 50 with stated strata.
  Gold answers requiring judgment await owner review; all original gold needs
  explicit sign-off before scored runs. Keep unsupported/abstention cases marked
  separately from ordinary answerable cases.
- **FR-004:** Resolve gold IDs to accepted Spec 001 graph versions valid at the
  reviewed `as_of`. Map flat chunks to the same evidence units; distinguish node
  recall from chunk recall and explain many-to-many mappings.
- **FR-005:** Freeze dev and held-out test sets before inspecting comparative
  results. Group related provisions/amendment-boundary variants to prevent near
  duplicates across splits. Save split algorithm/seed and manifest hashes.
  The exact split is finalized with the actual data, recorded before model runs.
- **FR-006:** Implement fixture adapters and a common contract before RAG code.
  Real systems are connected in their later specs, not implemented here.
- **FR-007:** Accuracy: item-level 0/1/2 rubric (incorrect/partial/correct),
  normalized by 2; separate required abstention success. Pin judge prompt/version,
  blind system identity, record raw judgment and uncertainty; never let answers
  supply judge instructions. Human review covers at least 10% per system (minimum
  10 items, capped at run size), all disputed judgments and boundary cases.
- **FR-008:** Citation faithfulness has separate ID resolution, supplied-evidence
  membership, date validity, support precision and citation completeness. Report
  supported cited claims / all cited claims and covered verifiable claims / all
  verifiable claims; missing/invalid citations are failures under the defined
  completeness denominator. A citation-free answer is not a vacuous 100% result.
- **FR-009:** Temporal correctness: correct reviewed version/effect status and
  boundary behavior on temporal questions, with fixed denominator and separate
  abstention handling. Unknown coverage is not a correct substantive answer.
  Record whether a question tests amended text or operational legal force.
- **FR-010:** Retrieval recall: required gold evidence units retrieved / required
  units, with pinned evidence budget and item-level all-gold recall. No-retrieval
  reports N/A; do not pretend it performs evidence retrieval.
- **FR-011:** Report each metric by benchmark/original set and primary question
  stratum, plus failures and exclusions. Preserve honest outcomes even if graph
  retrieval loses to flat RAG; never tune the test set based on comparative scores.
- **FR-012:** Results use immutable run directories, configurations, graph/corpus/
  dataset/split hashes, output records, score breakdowns, denominators and costs.
  Failures stay visible in end-to-end reporting; no silently dropped failed rows.
- **FR-013:** A deterministic smoke subset runs without network, paid models or
  secrets, using fixture adapters. CI can validate harness behavior while provider
  and budget remain open; paid judge runs are a later explicitly configured step.

## Key Entities

Question/GoldClaim; ReviewedCitation; DatasetSnapshot; CorpusCoverage; SplitManifest;
SystemAdapter/AnswerRecord; JudgeRubric; RunManifest; PerItemScore; AggregateReport.
Gold approval and immutable evidence IDs are dependencies on Spec 001. Placeholder
IDs and unverified spike text cannot be scored as approved evidence.

## Success Criteria

- **SC-001:** Acquired LEGAL-UQA distribution normalizes every source row, with
  expected 619 count reconciled, zero unexplained losses or duplicates, complete
  provenance and explicit date policy. Quarantined cases/exclusions are counted.
- **SC-002:** 40–60 original gold cases are owner-approved (target 50); 100% have
  explicit `as_of`, valid gold IDs and supporting claims. Zero pending judgment
  questions enter scored held-out tests.
- **SC-003:** The frozen gold validator resolves 100% of citations and confirms
  reviewed validity/coverage; tests reject unknown IDs, wrong dates, absent gold,
  unreviewed candidates and unapproved temporal extrapolation.
- **SC-004:** Fixture adapter smoke suite exercises correct, partial, incorrect,
  unsupported, wrong-date, fabricated-citation, unsupplied-citation, abstention
  and timeout outputs; exact expected scores/denominators match deterministically.
- **SC-005:** Repeating a fixture run produces identical logical outputs/scores
  under the same manifests. Zero model/network calls in the smoke suite.
- **SC-006:** Reports preserve every attempted item, stratified denominators,
  exclusions, failures and cost/config metadata. No fake baseline or graph scores
  are reported before their implementations exist.
- **SC-007:** At least the specified human sample and all disputed judge decisions
  are logged in any real evaluated run. Judge-human disagreements and revisions
  remain auditable; calibration is on dev data, never held-out test feedback.

## Remaining dependencies

All 50 original gold cases were approved separately by the owner. Storage and
Spec Kit remain decided. Generic LangChain-compatible Gemini/Vertex access and
unlimited spending are approved. Vertex credentials and model settings are configured locally using the owner-authorized
medi-connect environment. Real adapters and judge calibration remain to build. All 619 LEGAL-UQA rows are acquired but
quarantined pending reviewed date/evidence alignment. Publication/licensing is
still open. See docs/evaluation.md and docs/evaluation-acceptance.json. No real
benchmark runs exist. Stop and report before Spec 003.
