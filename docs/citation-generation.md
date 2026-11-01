# Citation-constrained generation — Spec 006

Implementation adds dated answering to the accepted retrieval, with canonical
version/relation citations and a separate claim support check. Final acceptance
requires actual development calibration and held-out judgment review; existing
corpus/gold approval is unchanged. No web UI or hosted API exists yet.

## Answering contract

The model receives only question/date, reviewed selected passages with canonical
IDs/provenance, and coverage warnings. It emits atomic claims, not free answer
prose. Code validates JSON and renders the final answer from passed claims.
Every citation must resolve, have been supplied, be independently reviewed and
valid at the half-open as_of window. Context is reconstructed from the approved
snapshot to reject altered passages. A relation claim must cite its source versions
alongside the relation; direction, qualifications and partial Article scope stay
visible. Structural nodes and unverified amendment operation text cannot be cited.

A separate injected model checks each eligible claim against only its cited
passages. Unsupported or uncertain claims are withheld from answer prose and
returned as rejected_claims with verifier_flags. Malformed/incomplete decisions
and support provider errors fail closed. The latter count as failed attempts;
semantic rejection is a flagged abstention/partial answer. Raw candidates remain
in ignored audit records. The answer reports its date, date assumptions and partial
coverage; structured date warnings, coverage gaps and rejection rationales are
available to Spec 007. These checks do not certify legal truth or current force.

## CLI

Use the approved combined point corpus (fresh), expanded point corpus, or original
historical corpus. Default date is UTC today; absent date coverage causes abstention.
The point corpus is covered only on 2025-11-21.

```sh
.venv/bin/python -m src.generation 'What does Article 10A provide?' --as-of 2025-11-21
.venv/bin/python -m src.generation 'What did Article 90 say before the 18th Amendment?' --panel historical --mode graph_v1
.venv/bin/python -m src.generation 'Quote Article 999' --as-of 2025-11-21 --cache-only
```

Mode choices: directed, routed_flat, plain_flat, graph_v1. All use the same generation
and verifier. --cache-only disables live embedding/chat calls; missing caches are
errors, not invented outputs. CLI audit responses contain local source-derived text;
do not publish them while the licensing decision remains open.

## Evaluation and review

Predeclared calibration: all seven original dev cases for historical graph_v1/plain
flat, plus seven deterministic type-stratified expanded dev cases for directed,
routed flat and plain flat (35 outputs across five system/panel combinations).
Selection uses only approved dev type/ID hashes, never held-out performance. Model,
prompts, SDK versions, code, corpus/index/gold and selected question IDs are frozen
in docs/generation-implementation.json before live calls. Prior source hash gates
and all three graph/vector table fingerprints are checked unchanged.

```sh
.venv/bin/python scripts/run_generation_evaluation.py --freeze
.venv/bin/python scripts/run_generation_evaluation.py --split dev
.venv/bin/python scripts/run_generation_evaluation.py --split dev --batch results/runs/ACTUAL_BATCH --cache-only
```

Calls are sequential, single-attempt and cached by exact prompt/model hashes.
Each attempted question writes an immutable atomic record, including failures.
--batch resumes those records without retrying failed questions. Original report
hashes must match on replay. Prompt caches preserve usage from the original call;
execution counters report new live calls separately. Monetary cost stays null.

The generated owner-review.md contains every development output, rejected claim,
support check, independent blinded gold-judge decision and supplied dated passage.
review-template.json binds exact pack/report/configuration hashes. Owner calibration
is recorded separately under docs/reviews/generation-calibration-owner.json; the
runner checks all five reports and the actual pack. Never self-approve that record.

Only after that review, --split test runs historical43 (graph_v1/plain flat) and
fresh149 (directed/routed/plain flat), using identical prompts/models/budgets within
each panel. Reuses already approved gold without authoring new legal answers.
New required human samples include boundaries, disputes, uncertainty, provider/judge
failures and all verifier rejections. The 168 expanded test cases remain unchanged
retrieval results; they are not used for tuning this generation build.

Metrics report released and pre-verifier candidate answers separately: normalized
0/1/2 judge accuracy, citation resolution/membership/date, semantic support among
assessed cited claims, gold-claim citation completeness, gold evidence recall,
required abstention and temporal correctness for tagged temporal cases. All-case
judged date correctness is an additional metric, not an expansion of the frozen
rubric. Pending judge decisions produce null/pending aggregates. Emitted-citation
precision cannot be interpreted as complete answer faithfulness. Generation,
support verification and gold judging use the same configured model: correlated
errors require human calibration and this is not an independent expert certificate.
LEGAL-UQA remains quarantined; no claim of graph-generated held-out accuracy until
those runs and reviews finish.

## Measured development state — 2026-10-14

Build frozen in 7101816; 35 outputs over 14 dev questions completed with zero
failures. The owner subsequently approved calibration with its disagreement documented. Main run made 87 actual chat attempts and
zero embedding calls; all three graph/vector stores were unchanged. Historical
graph/flat both scored 14/14 judge points. Expanded graph v2/routed flat both scored
14/14; plain flat 12/14. Citation completeness: historical 4/4 for both; expanded
15/15 graph, 14/15 routed flat, 12/15 plain flat. Emitted cited-claim support is
100% in these automated dev judgments, not proof of general faithfulness.

One routed-flat claim in expanded/137 was rejected by the support verifier while
the independent gold judge considered its candidate supported. Filtering reduced
completeness; no faithfulness improvement is established. The owner reviewed and approved retaining this disagreement before held-out calls. A separate post-initial-dev synthetic probe accepted an
exact synthetic quotation and rejected an unrelated phrase in one live support
call; this is not constitutional gold or a blind score.

Independent pipeline replay re-executed all 35 attempts (generation, verification,
judging and scoring from exact saved prompt/vector caches), matched every original
record/report, and made zero provider calls. For completed calibration replay use:

```sh
.venv/bin/python scripts/replay_generation_evaluation.py --batch results/runs/generation-dev-20261014T162834Z-9b44982b --output results/generation-replay-new.json
```

The immutable replay metadata already exists; repeated diagnostic executions must
use separately versioned metadata rather than replace it. Acceptance remains
conditional: see citation-generation-acceptance.json, results/generation-dev.json
and the concrete local owner-review.md linked in that summary. The held-out execution state is recorded below. Spec 007 has not started.

The owner approved calibration on 2026-10-14 with the disagreement documented;
docs/reviews/generation-calibration-owner.json binds the actual pack/configuration.
All 533 historical43/fresh149 held-out first attempts are complete. Original development records remain immutable pre-approval artifacts.

First-pass reports retain 33 provider pipeline failures and 23 pending released-answer judgments. A separate 26-request sequential judge follow-up preserves all 533 generated answers and all pipeline failures; two directed judgments remain unavailable (fresh/042 and fresh/139). See results/generation-test.json and results/generation-test-judge-followup.json.

Five first-pass reports replay exactly with zero live calls: 477 full pipelines and 23 generation/support-only checks; 33 failed pipelines are explicitly preserved. Separate offline auditing recomputes all conditional scores/reports and validates unchanged answers. The shared-success comparison is a post-hoc availability diagnostic, not a replacement for full-denominator results. See benchmark-comparison.md.

The final local review pack is results/runs/generation-test-20261014T164952Z-9b212981/judge-followup-v1/owner-review.md: 158 cases, including all 27 verifier/gold-judge disagreements and every follow-up case. Its exact hash and report hashes are in review-template.json and citation-generation-acceptance.json. Owner judgment review, explicit resolution of the two missing judgments and final acceptance remain pending. Do not start Spec 007. No further model retries are running.

## Available-judgment approval and final retries — 2026-10-16

The owner approved the previous 158-case pack’s available judgments, with disagreements retained. Approval: docs/reviews/generation-heldout-owner.json. Two separately authorized sequential retries completed the remaining directed judgments; no answer, verifier decision or pipeline failure changed. Results: results/generation-test-judge-followup-v2.json; zero-call score audit: results/generation-judge-followup-v2-audit.json. All 533 answers remain unchanged, with 33 original pipeline failures. The only remaining human review is the two new decisions in the v2 owner-review.md pack linked by citation-generation-acceptance.json. Spec 006 acceptance and Spec 007 remain pending that supplemental review.

Spec 006 accepted on 2026-10-16 after explicit owner approval of the two supplemental judgments (docs/reviews/generation-heldout-v2-owner.json). All review gates are satisfied. Historical first-pass/v1 pending records remain immutable; final conditional v2 has no missing judgments. All 33 pipeline failures and measured limitations remain. Proceed to Spec 007.
