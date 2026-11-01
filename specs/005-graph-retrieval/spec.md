# Feature Specification: Date-aware graph retrieval

**Branch:** `005-graph-retrieval` | **Created:** 2026-10-13
**Status:** Implemented and accepted for bounded retrieval; see docs/retrieval-acceptance.json.
**Input:** Handoff Spec 005, constitution 1.0.0, accepted graph/query/vector stores.

## User Scenarios & Testing

### Story 1 — Resolve the requested date (P1)

A caller provides an explicit `as_of` or a question with a full date, current-time
phrase, or before/after a sourced amendment. It receives the resolved date, basis,
assumptions and warnings before retrieval. No date extraction model is used.

**Independent tests:** freeze ISO/calendar date, source-backed amendment boundary,
retroactivity, conflicting anchors, year-only ambiguity and default-today cases.
Explicit `as_of` wins and conflicting question dates remain visible. "Before"
means the day immediately before sourced text effect; "after" starts at that
text-effect boundary, not the day after assent. Assent-based wording uses assent
only when explicitly requested. Dates of unsourced amendments are never guessed.
Year-only or range questions have no unique day: use UTC today with an explicit
ambiguity warning and retained candidate range, per the handoff's default rule.

### Story 2 — Expand dated vector entry nodes (P1)

Vector search selects reviewed provision-version entry nodes, then bounded graph
traversal adds parents, children, cross-references, exemption assertions and
relevant amendment metadata. Every legal evidence unit is reviewed and valid at
the resolved date. Absence remains explicit, not fabricated operative wording.

**Independent tests:** supplied seed fixtures show date-valid REFERS_TO and EXEMPTS
closure, contemporary qualifications, independent parent/child wording, expired
edge exclusion, deterministic ordering and budget truncation.

Structural inventory and instrument/change-event/operation metadata are separate
from legal citation units. No prior/future legal wording enters a point-in-time
request. Operations expose source hashes/locators, not unreviewed transcriptions.

### Story 3 — Measure retrieval honestly (P1)

Run retrieval-only evaluation against the frozen, approved 50 original cases,
separating seven dev from 43 held-out items. Compare flat budget 16 and graph
budget 16 with identical query vectors/date filters, plus a seed-only diagnostic.
Track gold-unit recall, all-required-unit recall, date integrity, budget, failures,
expansion contribution and per-stratum results. No answer generation or AI judge.

## Functional requirements

- FR-001: Generic library and JSON CLI; no HTTP, generated answers or Spec 006
  verification implementation. Query text goes to a replaceable embedding interface.
- FR-002: Reuse the accepted 3072-dimensional vectors without re-embedding the
  corpus or changing baseline tables/results. Entry ranking excludes flat relation
  documents; graph relation assertions enter through traversal. Rank by existing
  cosine distance with deterministic chunk-ID ties; deduplicate provision versions.
- FR-003: Freeze default entry_k=3, max_hops=2, evidence_budget=16 and node_limit=64
  before model-backed measurements. Changing configuration creates a distinct run.
  No tuning gold, ranking or traversal after inspecting held-out outputs.
- FR-004: Traverse containment both directions and stored REFERS_TO/EXEMPTS both
  directions for navigation only; preserve every relation's legal direction/scope.
  Include descendant/parent versions only when independently reviewed for as_of.
- FR-005: Relations are selected atomically with their supporting entry and any
  controlling proviso versions. A relation that cannot fit the budget is omitted
  with a truncation record. Never output a dangling qualification/evidence link.
- FR-006: Return canonical version/relation citation IDs, provenance, reviewed date
  windows, absence state, seed distances, traversal reasons, unknown nodes and
  explicit bounded scope. Metadata context is marked `citation_eligible:false`.
- FR-007: Empty global reviewed-date coverage skips remote embedding. Provider
  errors remain failures, not success with silently substituted evidence. Validate
  request/config/index/snapshot/vector compatibility; fail closed on corrupted inputs.
- FR-008: Cache actual query vectors by question/provider/task/model/config and
  checksum locally, outside Git. Evaluation calls are sequential with pacing;
  preserve attempts, failures, unknown usage/cost and immutable run directories.
- FR-009: Original gold/split, human reviews, accepted graph and baseline source
  artifacts are unchanged. Evaluation labels/answers never reach retrieval code.

## Success criteria

- SC-001: All frozen deterministic date cases pass, including before/after the
  retrospective 23rd Amendment and explicit-versus-question conflicts.
- SC-002: All frozen seed-closure fixtures and temporal/budget/qualification unit
  tests pass; zero unreviewed or wrong-date evidence, duplicate IDs or unclosed relations.
- SC-003: Local/reference and live Postgres ranking/expansion agree on identical
  query vectors; graph/baseline table fingerprints stay unchanged.
- SC-004: Offline retrieval/regression/CI selection and original fixture smoke pass
  without keys. Repeating cached retrieval yields identical logical hashes.
- SC-005: Actual sequential retrieval-only evaluation records all 50 attempted
  cases, split/strata/denominators, provider failures and fixed-config metadata.
  Measured quality is reported, not required to beat flat retrieval. Connectivity
  failures are a material limitation, never an invented measured success.

## Scope

Only existing 25 reviewed versions and 12 reviewed relations. No new legal text,
verified scope, benchmark gold, graph-generated answer score or publication.
Natural-language date parsing is deliberately bounded; unsupported/ambiguous
phrases report the assumed current date rather than infer an unsourced legal date.
Stop before Spec 006.
