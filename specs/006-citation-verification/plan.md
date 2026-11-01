# Implementation plan

## Constitution check

Evidence-only generation with canonical dated IDs; deterministic checks before
semantic verification; provenance and approved coverage preserved. Review gates
apply to model calibration/judgments, not routine implementation permission.
Spec Kit feature workflow created the 006 branch; spec/plan/tasks precede code.

## Build order

1. Define strict claim/context/support contracts and adversarial offline tests.
2. Implement evidence projection, deterministic checks and provider-neutral
   support assessment. Render only supported claims; preserve rejected candidates.
3. Integrate unchanged directed and historical retrieval behind injected adapters;
   CLI outputs structured results, warnings, source/date metadata and audit fields.
4. Implement sequential immutable call/attempt caches and evaluation manifests;
   compare equal contexts/budgets/prompts and released/pre-verifier metrics.
5. Run offline tests and snapshot/code integrity checks; commit the frozen build.
6. Run the predefined 14-question dev calibration across applicable systems,
   prepare a concrete owner review pack; stop held-out calls until approval.
7. After approval, run approved held-out panels sequentially, prepare required
   human judgment review, replay and publish metadata-only reports.

## Design

New modules under src/generation, src/verify and eval/generation reuse generic
ModelInterface, GraphSnapshot, CachedEmbeddings, ExpandedPgIndex and frozen
retrieval. No store migrations or modifications to retrieval modules. No extra
framework dependencies. Generation and support prompts are separate from the
blinded gold judge. Same configured model is a correlated judge limitation.
Answer strings are deterministic compositions of checked claims; raw candidates
are separately evaluated to make filtering effects visible. All model logs and
passages go under ignored results/runs; tracked reports contain hashes/aggregates.

## Implementation validation

32 new adversarial checks and 184 relevant regression checks pass; the existing
11-fixture smoke hash is unchanged. Unknown-article CLI abstains with zero model
calls. Held-out gate rejected an unapproved run before calls. Build frozen in
7101816 with source/configuration manifest; development execution is in progress.

Live dev and independent replay complete: 35 outputs, zero pipeline failures,
87 actual chat attempts, zero embedding calls, unchanged three graph/vector stores.
One support verifier/gold judge disagreement is retained for owner review. Separate
synthetic live support probe passes; independent replay matches all 35 records and
five reports with zero calls. Held-out and final acceptance remain pending human
calibration and judgment review. No tuning from held-out results.
