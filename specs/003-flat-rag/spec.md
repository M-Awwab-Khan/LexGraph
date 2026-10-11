# Feature Specification: Flat-RAG baseline

**Branch:** 003-flat-rag | **Created:** 2026-10-11
**Status:** Accepted for the bounded first-run baseline; owner calibration and held-out human reviews complete.
**Input:** Accepted Spec 001 graph, Spec 002 frozen gold and adapter contracts.

## User Scenarios & Testing

### Story 1 — Reproducible flat evidence retrieval (P1)

An evaluator can chunk, embed and retrieve the same reviewed corpus without graph
traversal or gold-dependent retrieval. Independent tests validate source/graph
hashes, chunk identities/offsets, deterministic sorting and date boundaries.
Only approved A/B versions and reviewed relation assertions enter the shared
corpus. Relation assertions are plain flat documents, not traversal shortcuts.
Absent states are explicitly metadata, never invented constitutional wording.
Unverified broader text and all 619 LEGAL-UQA rows remain excluded from scoring.

### Story 2 — Cited answers and isolated control (P1)

Flat retrieval filters reviewed half-open date windows, ranks by cosine distance
and returns a fixed evidence budget. Generation sees only question/date and
selected chunks with their source/evidence metadata; it never sees gold answers.
The answer schema has claim-level chunk citations. Missing evidence causes an
explicit abstention. Every citation is checked for resolution, membership and
date, with flags retained. The no-retrieval control is research-only, uses the
same generation model/settings, and never supplies evidence.

### Story 3 — Honest measured baseline (P1)

Run the accepted harness on the frozen original set, storing immutable outputs,
retrieved text, judge prompts/raw responses, usage/configuration and failures.
Calibrate the judge on the seven dev questions and synthetic citation fixtures;
obtain actual human review before interpreting held-out results. Never tune from
held-out results. Save required human-review items and revisions separately.
No claimed graph comparison before a graph system exists.

## Functional requirements

- FR-001: Freeze chunk configuration (1200 characters, 120 overlap), corpus,
  embeddings model/dimension/task types and source hashes before model results.
- FR-002: Use a replaceable embeddings interface and Postgres+pgvector, in a
  separate baseline schema; preserve Spec 001's accepted ingestion tables.
  Index identity includes corpus/chunk/model/vector hashes. Exact cosine ranking
  with deterministic ID tie-breaks is sufficient for this bounded corpus.
- FR-003: Retrieve from reviewed evidence at explicit as_of, with no graph
  expansion, gold IDs, answer text or question-specific amendment hand coding.
  Defaults for independent requests use UTC today and report the assumed date.
- FR-004: Use the configured Vertex model behind the generic LangChain interface.
  Pin package versions, actual prompts, decoding settings and retry/timeout
  settings. No secrets in manifests or logs. Failed provider calls remain visible;
  unknown billed cost stays null with known token usage reported.
- FR-005: Answer citations map chunk IDs to the same gold evidence units. Judge
  support uses actual cited chunk text, not merely the full gold provision.
  Preserve raw malformed outputs and flags, with failed items in denominators.
- FR-006: No-retrieval is an isolated offline control; no product API/UI is added.
- FR-007: Frozen dev/test split and gold approval hashes are unchanged. Real dev
  runs create a concrete human calibration pack. Required human review is never
  agent self-approved. If provider access fails, record the failure and complete
  independently testable work without claiming live acceptance.

## Success criteria

- SC-001: Rebuilding corpus yields identical hashes/IDs and zero unreviewed units;
  all chunks have exact parent spans, evidence mapping and source provenance.
- SC-002: Vector index rejects corrupt vectors/dimension mismatches; date-filter
  retrieval excludes expired and out-of-coverage units, ties are deterministic.
  Live stored-vector results agree with a pure cosine reference.
- SC-003: Adapters reject malformed generation, flag unknown/unsupplied/wrong-date
  citations, abstain without evidence, and keep the no-retrieval control isolated.
- SC-004: Offline baseline tests and existing evaluation smoke pass without keys.
- SC-005: Vertex chat and document/query embeddings connectivity is measured;
  actual successes/failures and usage metadata are recorded honestly.
- SC-006: Dev evaluation produces auditable output/judge records and a human
  calibration pack. Held-out execution waits for human dev calibration review.
- SC-007: Held-out original baseline/control reports preserve every attempted
  item, strata, failures and frozen manifests; required human samples reviewed.
  Pending human review/provider access means conditional acceptance stays open.

## Scope and decisions

The source site and dataset publication decisions remain open. Derived corpus,
vectors, raw model outputs and review packs stay local/ignored. Baseline metadata
and aggregate reports can be tracked without publishing source text or secrets.
No Spec 004+ implementation, hybrid traversal, API, UI or gamification here.
