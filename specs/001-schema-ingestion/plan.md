# Implementation Plan: Schema and ingestion

**Status:** Implemented for owner-approved scope; final acceptance evidence in docs/ingestion-acceptance.json.
**Spec:** [spec.md](spec.md). See the SC-001–006 acceptance report.

## Constitution check

Evidence/provenance and verified flags are required at import; date coverage is
explicit; no invented text; deterministic operations with failure preconditions;
measurable acceptance checks; re-runnable hashed pipeline. Query/generation
integrity will be implemented in later specs, never relaxed by ingestion.

## Design approach

Use Python and Postgres + pgvector. Owner scope and SQL schema are recorded.
Prefer immutable version rows with date-range exclusion constraints per provision;
use stable compound structural identifiers for Schedule parts/sub-parts/items.
Keep sourced date assertions and approved resolutions separately. Compare article
and clause windows so independently materialized clauses cannot disagree with
their parent. Use transactional imports plus quarantined drafts and a reviewed
coverage manifest; no vector embeddings or query API in this phase.

Build stages: snapshot validation -> classified source inventory -> structure and
annotated-text parse -> sourced operations -> deterministic candidate application
-> human review -> validated transactional load. Snapshot failures and uncertain
operations stop only the affected chain and exclude it from coverage.

## Validation

Use pytest for parsing/operation failure cases and Postgres integration tests for
range exclusions, predecessor constraints, rollback and idempotency. Source
fixtures include real sample boundaries and reviewed hand fixtures, not generic
success-only mocks. Freeze hashes and primary-source locators. Acceptance is the
SC-001–006 report, with legal review separately signed by the owner.

## Dependencies / risks

Database, bounded fixture approval, source replay and structural primary-edition
reconciliation are complete. Unknown instruments and conflicting current displays
stay quarantined; legal-wording/currentness certification is not asserted. Original raw bytes remain local; provide a URL/hash acquisition
manifest for reproducibility until publication rights are resolved. Offline
spike scripts are experiments and are not silently promoted to the parser.

## Deliverables and stop

Reviewed schema/migrations, ingest modules, repeatable import command, structured
coverage/discrepancy report, invariants and rerun evidence. After acceptance,
implement Spec 002; drafting it now is permitted by the handoff's first actions.
