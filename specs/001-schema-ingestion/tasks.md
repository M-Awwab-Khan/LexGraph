# Tasks: Schema and ingestion

**Status:** Completed for the owner-approved temporal scope and reconciled current structural inventory.

- [x] T001 Owner approves spec, coverage subset and date/operation review policy.
- [x] T002 Reconcile four spike samples against primary instruments; sign fixtures.
- [x] T003 Finalize version/coverage/review schema and stable identity convention.
- [x] T004 Add migrations and database invariant failure tests; provision Postgres.
- [x] T005 Implement inventory classification and immutable-source validation.
- [x] T006 Parse full hierarchy and separate notes/omissions; test lettered and nested cases.
- [x] T007 Implement sourced operation extraction/application and precondition failure tests.
- [x] T008 Model independent Schedule timelines and qualified temporal relations.
- [x] T009 Implement review quarantine, signed approvals and coverage manifest.
- [x] T010 Load transactionally; test rollback and repeat-import equivalence.
- [x] T011 Produce SC-001–006 report and obtain human fixture sign-off.

Tasks are sequential where evidence/schema depend on prior review; parallel
agent work has not been requested. Do not begin retrieval/generation here.

Acceptance evidence: `docs/ingestion-acceptance.json` and `docs/validation.md`.
T002 retains Article 8 and older history as unverified Tier C per owner policy;
existing A/B fixture approval is hash-pinned and raw-source replay matches it.
T006 retains whole source displays for Article 274 and Schedule 4 duplicate labels
and quarantines ambiguous children rather than inventing repairs. Preamble,
Annex, multi-letter articles and primary-only inactive entries are represented.
T007 supports explicit sourced exact operation recipes; unknown/proposed documents
are inventoried without inferred enactment or unsupported historical coverage.
This completion does not certify all current wording or general operational history.
