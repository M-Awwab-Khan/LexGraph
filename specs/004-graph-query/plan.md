# Implementation Plan: Graph query API

**Spec:** [spec.md](spec.md)
**Status:** Complete; live parity, immutable-table checks and all regression gates passed.

## Constitution check

Pure Python selection and traversal; Postgres read-only snapshot; no models.
Every request resolves a date, even history/navigation, and reports assumptions.
All text is owner-reviewed with provenance; no parent assembly or extrapolation.
Existing licensing and gold approval scope remain unchanged.

## Design

A validated `GraphSnapshot` normalizes nodes, reviewed versions/relations,
operations, instruments, events, reviews and source identities. `GraphAPI` selects
half-open versions, preserves absence, joins chronology and qualified edges,
and traverses structure with deterministic ordering. PostgreSQL exports actual
physical columns under repeatable-read/read-only transaction, checks redundant
attributes/provenance/link integrity, and validates against the accepted graph
snapshot hash. The store is loaded once per CLI/service lifetime; refresh means
constructing a new snapshot. Caller receives defensive copies.

Expose a library and JSON CLI, rather than add transport/framework dependencies
before web requirements. Existing container-local psql is the replaceable DB
transport; no exposed ports or secret configuration changes. Store schema is
already accepted; only read queries are necessary.

## Build order and validation

1. Freeze query fixtures from accepted IDs/date windows; save hash before code.
2. Implement validated snapshots and source-independent corruption tests.
3. Implement five query methods and CLI; add real approved-fact checks.
4. Compare all frozen cases with live Postgres. Record graph/baseline fingerprints
   before/after, deterministic repeat hashes and regression smoke.
5. Record scoped acceptance and commit. Stop before Spec 005.

## Decisions and limitations

Relationships are only outgoing REFERS_TO and incoming EXEMPTS, with no inferred
reverse legal meaning. Descendant-inclusive reference/history results preserve
actual source/target IDs. Structural children list the reconciled inventory and
independent dated states, not historical hierarchy validity. History is amended
text chronology, not a knowledge-at-time or legal-force certificate. Generic
synthetic fixtures use conspicuously nonlegal strings; legal facts remain pinned
locally and hash/ID/date metadata may be committed.

## Completion

85/85 frozen queries and 36/36 relation boundary checks passed with identical
bundle/Postgres/repeated output hashes. Full regressions: 109 offline, 13 DB;
final graph/baseline/harness input checks: 84 passed. CI selection: 78 passed,
6 source-dependent cases deselected. All 14 graph/baseline fingerprints unchanged.
See `docs/graph-query-acceptance.json`. Spec 005 is unstarted.
