# Feature Specification: Graph store and deterministic query API

**Feature Branch:** `004-graph-query`
**Created:** 2026-10-12
**Status:** Implemented and accepted for the bounded approved graph; see docs/graph-query-acceptance.json.
**Input:** Handoff section 9, constitution 1.0.0, accepted Specs 001–003.

## User Scenarios & Testing

### Story 1 — Retrieve reviewed wording for a date (P1)

A caller requests an Article, Clause or ScheduleEntry by stable identity and
receives the independently reviewed version, or explicit absence/unknown.

**Independent test:** all 25 approved versions at their start, last covered day,
and exclusive end, including 2010/2011/2025 changes and 2015/2017/2019 sunsets.

**Acceptance scenarios:**
1. A reviewed absent-state version returns `absent` with its evidence and empty
   stored text; uncovered dates return `unknown`, with no substitute wording.
2. An unverified whole Article 175 remains unknown even where clause 1 or its
   clause 3 proviso has reviewed evidence. No automatic article assembly occurs.
3. Omitted dates resolve to UTC today, with `assumed_date:true`. Malformed dates
   and invalid identities are rejected; valid missing IDs return `not_found`.

### Story 2 — Inspect reviewed history and qualifications (P1)

A caller gets amendment/expiry/coverage-baseline history and date-filtered
cross-references or Schedule exemptions with exact qualifications and provenance.

**Independent test:** distinguish 23rd Amendment assent (2017-03-30) from deemed
text effect (2017-01-07), and test the 2017 and 2019 relationship boundaries.

**Acceptance scenarios:**
1. History reports chronological predecessor IDs, coverage windows, sourced
   events, exact operation identities/targets/source hashes and separate instrument dates.
   Raw source-operation transcriptions are not independently reviewed wording. It never invents a
   commencement event for the beginning of reviewed demonstration coverage.
2. Exemptions retain Article 8(1)/(2), via 8(3)(b), and entry-specific qualification.
   Article 8 wording stays unknown. No blanket statutory exemption is inferred.
3. Cross-references may include descendants (default true), but each edge retains
   its actual originating provision ID. Exact-node mode is available.
4. Empty edge results describe bounded reviewed scope, never certify absence of
   all constitutional cross-references or exemptions.

### Story 3 — Navigate a reproducible read-only graph (P2)

A caller lists direct children or bounded descendants from the reconciled
structural inventory, with each provision's independent date coverage status.

**Independent test:** preserve lettered article identities, immediate parent
links and deterministic natural ordering; repeated IDs do not collapse.

Structure is explicitly an unversioned inventory, not certification that every
listed node existed at the query date. Unverified wording is never emitted.

## Functional requirements

- FR-001: Provide Python methods `get_article`, `amendment_history`, `cross_refs`,
  `exemptions`, and `children`; all accept `as_of` or report UTC default today.
  `get_article` accepts Article/Clause/ScheduleEntry IDs without fuzzy matching.
- FR-002: Provide a JSON CLI using the same service. A network HTTP transport,
  NL date interpretation, embeddings, generation and UI are later-spec work.
- FR-003: Read the existing accepted Postgres tables in one read-only repeatable
  read snapshot. Preserve ingestion and baseline schemas; no migration needed.
  A validated in-memory snapshot supports source-independent unit tests and
  frozen local-bundle parity checks.
- FR-004: Normal responses expose only reviewed Tier A/B versions and reviewed
  relations. Include node/version/relation IDs, hashes, source locators, review
  IDs and reviewed half-open coverage. Keep Tier U/C text out of every response.
- FR-005: Surface `present`, `absent`, `unknown`, `not_found`; structural results
  and empty relation scopes carry explicit bounded/unversioned semantics.
  Reviewed amended text is not a certificate of operational legal force.
- FR-006: History is the complete stored reviewed chronology, annotated with the
  requested date; events after that date remain labeled future relative to it.
  No reconstruction of what was knowable on an earlier date is claimed.
- FR-007: Canonical ordering, defensive copies, strict inputs, finite traversal,
  corruption checks and verified provenance are mandatory. SQL input is encoded,
  never interpolated as raw identifiers or executable fragments.
- FR-008: Freeze deterministic evaluation expectations from existing owner-approved
  IDs/date windows before implementation. Do not edit original gold/splits or
  run model calls. Output metadata-only results in `results/`.

## Success criteria

- SC-001: 100% agreement with the frozen deterministic query cases, including
  all reviewed provision boundaries, unknown dates and amendment/expiry events.
- SC-002: All 12 relation intervals agree at start/last/end; qualifiers and
  both relation and controlling evidence versions are returned unchanged.
- SC-003: Children/history traversal is deterministic; parent/descendant/letter
  identity and partial whole-article coverage checks pass.
- SC-004: Invalid dates/IDs/depth, damaged hashes/provenance/review, cycles,
  overlaps and dangling references fail explicitly; no U/C wording leaks.
- SC-005: Live Postgres and frozen-bundle outputs agree on every query case;
  accepted graph and baseline table fingerprints are unchanged after queries.
- SC-006: Offline graph tests and existing harness smoke pass without model keys;
  source-independent tests join CI. Repeated eval produces the same logical hash.

## Scope

Existing 25 reviewed versions, 12 relations and reconciled structure only.
No new legal wording, scope promotion, source acquisition or gold judgment.
No Spec 005 retrieval or graph-versus-flat benchmark runs in this feature.
