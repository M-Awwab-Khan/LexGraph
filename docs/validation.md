# Validation — 2026-10-10

## Current source-spike validation

- Git initialized successfully; initial scaffold commit `2f8e8c8` exists.
- Original constitution index acquisition succeeded (HTTP 200), with its original
  21,479 bytes and SHA-256 recorded in the spike and source inventory.
- 152 snapshot manifests covering 152 URLs revalidate against original bytes,
  sizes and SHA-256. Total response bytes: 9,056,198. All remain unverified.
- Bounded linked-source traversal completed: 144 successes, one recorded 404,
  zero pending discovered links. Exit status 1 correctly exposes the failed link.
  This is not a corpus-completeness or currentness certificate.
- Current-display inventory scan: 33 part/chapter pages, 308 distinct displayed
  article identifiers, including omitted/lettered provisions. No ingestion claimed.
- Required primary 4th, 5th, 21st, 23rd and 27th Gazettes and official 2025
  consolidation acquired; source hashes/URLs are in `docs/source-inventory.json`.
- Offline reconstruction rerun produced 21 article text candidates and three
  scoped temporary First Schedule events. Source locators, limitations and
  `verified:false` are retained. Human-verified versions remain zero.
- Latest successful rerun: 09:53:55–09:53:58 UTC; command elapsed 2.52 seconds.
  Per-article CPU/wall execution measurements are stored in the local candidate
  JSON; these do not estimate human legal review effort.
- `python3 -m pytest tests/test_source_spike.py -q`: **8 passed in 0.29s**.
  Tests cover exact original bytes/provenance, distinct preserved snapshots,
  failed downloads, bounded links, absent/ambiguous amendment preconditions,
  corrupted-source rejection, missing required source stop, source selection by
  retrieval time, and real-candidate provenance/selected temporal checks.
- Python 3.12, Beautiful Soup 4.13.4, pytest 8.3.5 and system `pdftotext` were
  already available. No packages or database were provisioned.
- Root constitution and `.specify/memory/constitution.md` remain byte-identical.
- `git check-ignore` confirms raw bytes and generated legal-text review artifacts
  are excluded. Git whitespace validation passed.

## Prior scaffold checks (historical)

Specify 1.1.3 and generic Spec Kit initialization were confirmed in the previous
session. Isolated synthetic snapshot checks passed then. That session's DNS/Git
blockers are superseded by the successful acquisition/initialization above.

## Scoped Spec 001 implementation

Owner approval and exclusions are pinned in `docs/reviews/owner-2026-10-10.json`.
The following supersedes historical statements about zero verified versions and
an absent database above; the original experiment output is still unverified.

- Python source/spike/ingestion checks: **24 passed in 13.08s**.
- PostgreSQL 17 runs in isolated container `lexgraph-pk-db`, with no published
  ports and persistent volume `lexgraph-pk-data`. Cached image digest:
  `pgvector/pgvector@sha256:be400b50812ab2cc908ed78593fda2e51e3b45fe774fa637f1c7b16e68531d95`.
- Enabled extensions: vector 0.8.3, btree_gist 1.7, pgcrypto 1.3.
- Final database `lexgraph_pk` loaded the deterministic bundle
  `7d477c9951eb27115f6064323c5b6e1f932a17f0f25b398b75474c7a6647344f`.
- 1,688 structural nodes; 308 article identities; 1,668 text versions:
  Tier A 7, Tier B 18, Tier C 21, Tier U 1,622. Only A/B are verified and
  evaluation eligible. Twelve reviewed qualified temporal relations.
- Every pinned approval/source is validated before the transaction. Half-open
  boundaries, no extrapolation, independent Article 175(1), sunset/restoration,
  qualification scope, missing source, bad hash, proposed instrument, operation
  date conflicts, overlaps and predecessors have deterministic Python checks.
- Two independently initialized databases produced identical per-table logical
  fingerprints. Reimport returned `unchanged` and preserved every row count.
- Database rejection checks insert a sentinel then force an invalid transaction;
  full fingerprints must remain unchanged after failure. **7 passed in 38.77s** with `LEXGRAPH_DB_TESTS=1 python3 -m pytest
  tests/test_postgres_ingestion.py -q`. Checks cover cycles, dangling parents,
  immutable Tier C review, overlaps, incorrect AMENDS dates and proposed acts.

| Criterion | Current evidence | Status |
| --- | --- | --- |
| SC-001 | Source hashes/lengths and pinned provenance pass; full date/status assertion classification incomplete | Partial |
| SC-002 | 308 articles and 7 schedules reconcile to HTML inventory; 3 clause ambiguities quarantined; primary full-edition reconciliation incomplete | Pending |
| SC-003 | Approved Tier A/B wording/date fixture pins match; Tier C excluded | Pass for approved subset |
| SC-004 | Python invariants and temporal boundaries pass; SQL constraints reject invalid records | Pass for approved subset |
| SC-005 | Two clean database imports match; repeat is unchanged | Pass |
| SC-006 | Mutated source/review, missing source, ambiguous operation, proposed/status and date failures tested | Pass for tested fixtures |

## What remains

No full Schedule history, continuous operational legal-force history, complete
primary-source reconciliation of current text, Preamble/Annex parser coverage,
or general amendment/status extraction. Clause ambiguity remains in Articles
63, 260 and 274. Spec 001 acceptance is incomplete; Spec 002 is approved but
unimplemented. No LEGAL-UQA acquisition, original gold answers, evaluation
harness, model/provider setup or benchmark scores. Spec 003 remains unstarted.

## Final Spec 001 acceptance — 2026-10-11

This section supersedes the implementation gaps reported above for the previous
001.1 parser revision. The [machine-readable report](ingestion-acceptance.json)
contains bundle identity, per-table database fingerprints, source classification,
all primary reconciliation records and declared exclusions.

- Python source/parser/review/operation checks: **28 passed in 29.83s**.
- Final Postgres checks: **11 passed in 80.68s**, including deferred event
  requirements, temporal boundaries, repeat imports and transaction rollback.
- Final graph: **329 article identities**, **1,781 nodes**, **1,761 versions**:
  A 7, B 18, C 21, U 1,715. Only the unchanged 25 A/B versions are reviewed;
  no extra historical wording was promoted.
- Primary-PDF contents independently reconcile 312 HTML identities plus 17
  inactive primary-only entries. Four multi-letter HTML identities were absent
  from the original 308-item discovery scan. The original inventory is preserved.
- Preamble/Annex, annotated clause labels, proviso context and definition context
  parse successfully. Whole Article 274 and Fourth Schedule displays are retained,
  but ambiguous clause/entry identities are quarantined and reported.
- All 152 frozen acquisitions revalidate original hashes and lengths. URL/hash
  pairs and nonempty locators are required for every text, operation, instrument,
  relation, structural node and change event.
- Eight exact raw-source reconstruction recipes match the previously approved
  Article 6/90/175 fixtures. Scan insertions remain human-approved pinned text.
- Five dated enacted instruments, 13 AMENDS operations, 12 scoped temporal links
  and 25 dated events (13 amendment, 5 expiry, 7 coverage-baseline) load atomically.
- Production revision `lexgraph_pk_v2` and independent `lexgraph_pk_v2_repro`
  match all 12 logical table fingerprints (run timestamps excluded). Repeat imports return `unchanged`.
  Earlier imports/databases are preserved rather than edited in place.
- Final deferred-event constraints require each reviewed version to have a dated
  change event at commit; dates must match the linked instrument or reviewed
  earliest coverage baseline. Exact approved-scope comparison rejects a modified
  reviewed text even when its hash has been recomputed.

SC-001–006 pass for bounded owner-approved ingestion and reconciled current
structural identity coverage. Passing does not certify all current wording,
operational legal-force history or 2026 currency. Unknown/proposed documents
cannot create dated AMENDS. Source defects outside approved scope remain
quarantined; no inferred fixes or unsupported legal dates are emitted.
Spec 001 acceptance was followed by the offline Spec 002 implementation below.

The final normalized fingerprint comparison, including the ingestion manifest,
was rerun after expansion: **1 passed, 10 deselected in 18.68s**. Both databases
match all 12 tables with only ingestion-run timestamps excluded. Whitespace and
constitution mirror checks passed; raw and derived legal text remain ignored.


## Spec 002 offline acceptance — 2026-10-11

LEGAL-UQA: 619/619 imported; zero unexplained losses/duplicate IDs/missing fields;
all 619 contexts exactly match author context IDs. All remain quarantined pending
reviewed dates and evidence mapping. The linked PDF's 2018 edition cutoff is not
silently replaced by the paper's bibliography year or retrieval date.

Owner approved all 50 original gold cases; exact case/pack hashes and all dated
graph IDs validate. Frozen originals have 7 dev / 43 test cases; whole connected
Schedule/proviso family remains held out. No held-out model scores were inspected.
Offline evaluation tests: **19 passed in 2.31s**. The synthetic smoke suite repeats
with identical logical results and contains 11 attempts, including one intentional
timeout. The generic model interface is fake-client tested; no actual model calls.

See evaluation-acceptance.json and evaluation.md. SC-001–006 pass offline;
SC-007 is conditional on a real run, with a defined minimum human-review protocol
but no real run reviewed. These checks provide no model-performance evidence.
Spec 003 remains unstarted, per the handoff report gate.


## Spec 003 acceptance — 2026-10-11

54 offline tests passed in 30.97s; 11 Docker/Postgres integration tests passed in
121.22s. CI's source-independent selection passed 22 checks with four explicitly
local-source checks deselected. Baseline/harness tests passed 26 checks after
post-run reliability fixes. All ingestion fingerprints/invariants remain intact.
The constitution mirror is unchanged.

Actual Vertex chat/document/query probes succeeded. A 37-chunk, 3072-dimension
pgvector index matches reference ranking on five dates. Both seven-case dev packs
were owner-reviewed before held-out calls. Both held-out systems attempted all
43 items. Owner reviewed 23 required cases/system and approved two schema-only
judge corrections; no pending judgments remain. Flat accuracy is 58/86, control
10/86, including eight HTTP 429 and one HTTP 504 failures respectively.

Acceptance and exact limitations are in flat-baseline-acceptance.json. Raw reports
are immutable; later local-coverage/usage/truncation safeguards do not replace
first-run scores. No graph comparison or LEGAL-UQA scoring occurred. Spec 004
remains unstarted.

## Sequential failed-request follow-up (2026-10-11)

Nine failed requests retried with concurrency one and a 15-second pause. Eight
returned answers, one flat generation returned HTTP 504; no embedding HTTP 429
recurred. One failed judge call retried against its saved answer and succeeded.
Both retry scripts pass syntax checks; frozen evaluation-input checks and index
validation passed before execution. Review-pack and follow-up audit SHA-256,
all nine owner records, zero pending score judgments and combined aggregate
consistency checked. Original first-run report bytes and results remain intact.
Owner-approved follow-up: flat 70/86, control 10/86; no next spec started.

## Spec 004 — deterministic graph queries (2026-10-12)

Implemented in d8f967b after freezing the specification and 85 metadata-only
ID/date expectations in 7926883. Accepted snapshot SHA-256:
`39d8bafb98973ee757e54baabb2432096db78f9db67e624e0bc56492a0a54fb6`.
Live Postgres/bundle parity: 85/85 query cases; 36/36 relation start/last/end
checks, including exact qualifiers and controlling version IDs. Repeat eval
logical hash: `eac78ab594d10e85f1adfd3df5b194a41bd7c082abb64e26548bbeb2254607f0`.
All 14 graph/baseline table fingerprints unchanged. Separate reproduction DB
snapshot matches. No migration or model call; existing gold/split hashes unchanged.

Full offline regression: 109 passed in 76.95s; DB regression: 13 passed in
221.61s. After three additional strict input checks, targeted graph/baseline/
harness suite: 84 passed in 11.45s, final live eval hash unchanged. Final CI
selection: 78 passed, 6 local-source cases deselected in 2.15s. Existing smoke:
11 synthetic cases including the intentional timeout; logical hash unchanged
(`96a2c9a333aff099fe87f3d8ebe6f9ba3e642f8eb227119fef85ae9c1c3dcc87`).
Hosted CI not run. Constitution mirror and whitespace checks pass.

See docs/graph-query.md and docs/graph-query-acceptance.json for API semantics
and limits. These are deterministic fact/query checks, not generated-answer
benchmark accuracy. Spec 005 has not started.

## Spec 005 — date-aware graph retrieval (2026-10-13)

Contract/defaults frozen in cadd30c; implementation 60eda8e before live results.
25/25 frozen date cases and 4/4 approved seed closures passed. Full offline
regressions: 152 passed in 16.57s; DB regressions: 14 passed in 49.11s; CI
selection: 116 passed, 8 local-source cases deselected in 0.57s. Synthetic smoke
logical hash unchanged (11 fixtures, including intentional timeout).

All 50 originals attempted, seven dev/43 held-out; 47 live sequential embeddings
with 3-second pauses, one HTTP attempt each, zero provider failures; three global
coverage skips. No generation/judge call. Live/reference rank and expansion
parity passed for 47 queries and five stored-vector date checks. All 14 graph/
baseline fingerprints unchanged. Cached replay made zero provider attempts and
matched logical hash `2324bcfcc6134622c0bd33e9b77a59901d5c0ca809627e4f6409483c0dbecfd4`.

Held-out required-unit recall: graph 69/71, flat16 71/71, seed-only 57/71. All
graph units date-valid; relation support closed. Graph does not beat flat16.
Misses original/025 and original/031 remain; dev original/019 has unrelated
evidence rather than no-evidence status. These are retrieval metrics, not
correct-answer/abstention judgments. Original gold/split and baseline files
unchanged; no held-out tuning. Source/code/contract hashes and whitespace/
constitution-mirror checks pass. Hosted CI not executed. Spec 006 not started.

## Spec 006 — generation/verifier implementation (2026-10-14)

32 new offline tests cover canonical context integrity, membership/review/date
checks, relation source closure, malformed generation/support decisions, semantic
rejection/uncertainty, provider failure sanitization, partial rendering, absence,
assumed dates, cache checksums, candidate/released metrics and calibration gates.
The relevant combined regression passes 184 tests; the 11-fixture smoke hash
remains 96a2c9a333aff099fe87f3d8ebe6f9ba3e642f8eb227119fef85ae9c1c3dcc87.
All 14 source files of the consolidated existing benchmarks and constitution
mirror were checked unchanged. CLI unknown Article 999 at the approved point
returns abstention, coverage gap and zero generation/support calls.

Source/model/prompt/SDK/index/gold configuration frozen before dev model calls:
923c3f99ceddd647c8b971aebfad4a4ed1cef60f9dc005e21320d5ddc5301420.
The test-run gate was exercised without owner calibration and rejected before
held-out calls. No new held-out answer metrics or final Spec 006 acceptance
can be claimed until calibration and required judgment reviews finish.

Live dev: 35 outputs, five system/panel combinations, 14 unique questions; 87
actual chat attempts, zero embedding calls, zero pipeline failures. All table
fingerprints unchanged. One verifier/judge disagreement remains in expanded/137
routed-flat (withheld claim, completeness decreases). Additional synthetic live
support probe accepts a provided quotation and rejects an unrelated phrase in
one call; separate from legal benchmark metrics. Independent cache-only pipeline
replay re-executes all 35 outputs and matches every report hash with zero provider
calls. Concrete owner calibration review is pending; no held-out generation.

## Spec 006 resumed execution and replay audit (2026-10-15)

Owner approved development calibration with its documented disagreement, then explicitly stopped the held-out batch after 94 saved attempts. At the owner’s continuation request, the same frozen batch resumed without repeating saved attempts or failures. The standalone replay checker now replays generation/support for successful outputs with failed judgments, while preserving and explicitly listing unreplayed judge failures. It validates every original attempt checksum. Frozen generation/verifier/evaluation code and configuration are unchanged. Three targeted replay/review audit tests passed in 0.14s. Held-out comparisons and required human review remain incomplete.

Historical held-out checkpoint replay: both completed reports match exactly, with zero model/embedding calls. Re-executed 66 complete successful pipelines and five generation/support-only outputs with original failed judgments preserved. Fifteen pipeline failures remain explicitly unreplayed. This checkpoint covers historical comparisons only, not the unfinished fresh panel. Metadata: results/generation-historical-checkpoint-replay.json.

## Spec 006 held-out completion (2026-10-15)

All 533 first-pass attempts saved, including 33 provider pipeline failures and 23 unavailable released-answer judgments. All five report hashes match independent zero-call replay: 477 full pipelines, 23 generation/support-only outputs, 33 explicitly preserved unreplayed failures. Final database fingerprints match development; all 14 prior benchmark sources and constitution mirror remain unchanged.

A separate conditional follow-up made 26 sequential judge requests for 25 cases, preserving every answer, support decision and pipeline failure. Two fresh directed judgments remain unavailable (rate limit/504); other released-answer judgments are complete. All 533 answer identities and conditional scores/reports recomputed in an offline audit. Focused generation/review/replay/follow-up suite: 39 passed in 0.21s. Required human pack retains all 158 original required cases and indexes 27 verifier/gold-judge disagreements. No owner approval is inferred. No Spec 007.

## Spec 006 final judge retries (2026-10-16)

Owner approved the 158-case available-judgment pack; exact pack/report hashes validated before recording approval. Two separately authorized sequential judge calls completed fresh/042 and fresh/139. Generated answers, support decisions and all 33 pipeline failures remain unchanged; original first-pass and v1 reports are preserved. Delta review includes only the two new judgments. Targeted follow-up/review/replay tests: 8 passed in 0.36s, including a regression preventing previously approved cases from being requested again. Frozen model/generation/verifier code remains unchanged. Supplemental owner review remains pending.

Spec 006 accepted on 2026-10-16 after explicit owner approval of the two supplemental judgments (docs/reviews/generation-heldout-v2-owner.json). All review gates are satisfied. Historical first-pass/v1 pending records remain immutable; final conditional v2 has no missing judgments. All 33 pipeline failures and measured limitations remain. Proceed to Spec 007.

## Spec 007 — local research web app (2026-10-16)

Python relevant regression: 107 passed, 2 local-source cases deselected, 3.77s; 11 new API cases validate dates/requests, source browsing, safe projection, withheld claims, concurrency, HTTP origin/size/type controls and unknown abstention. Vitest: 5 passed; production Next build and TypeScript checks pass. Playwright over the real Next/Python HTTP path: 2 passed in 10.3s using synthetic fixture evidence, testing citation inspection/focus, withheld flags, date clearing, keyboard tabs, reviewed absence and mobile overflow. Desktop/mobile screenshots inspected locally.

Real source smoke through the runtime proxy returns 220 reviewed edition provisions and Article 6 as present on 2010-04-19 with two historical versions; no model call. Real answer adapter abstains for Article 999 on 2025-11-21 with zero chat/embedding provider attempts. Frozen generation source hashes, all 20 accepted benchmark inputs and constitution mirror remain unchanged. No new answer-quality evaluation or source publication. Hosted CI configured but not run. See research-web-acceptance.json for scope/limitations.
