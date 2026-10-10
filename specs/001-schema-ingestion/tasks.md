# Tasks: Schema and ingestion

**Status:** Scoped implementation tested; remaining acceptance gaps below.

- [x] T001 Owner approves spec, coverage subset and date/operation review policy.
- [ ] T002 Reconcile four spike samples against primary instruments; sign fixtures.
- [x] T003 Finalize version/coverage/review schema and stable identity convention.
- [x] T004 Add migrations and database invariant failure tests; provision Postgres.
- [x] T005 Implement inventory classification and immutable-source validation.
- [ ] T006 Parse full hierarchy and separate notes/omissions; test lettered and nested cases.
- [ ] T007 Implement sourced operation extraction/application and precondition failure tests.
- [x] T008 Model independent Schedule timelines and qualified temporal relations.
- [x] T009 Implement review quarantine, signed approvals and coverage manifest.
- [x] T010 Load transactionally; test rollback and repeat-import equivalence.
- [ ] T011 Produce SC-001–006 report and obtain human fixture sign-off.

Tasks are sequential where evidence/schema depend on prior review; parallel
agent work has not been requested. Do not begin retrieval/generation here.

Remaining: T002 needs whole-current primary reconciliation beyond approved
fixtures; T006 needs resolution of clause ambiguities in Articles 63, 260 and
274 and complete non-article structural coverage; T007 needs general operation
extraction/application beyond the sampled instruments; T011 awaits full SC-002
and broader acceptance. Owner fixture approval is already recorded; do not ask
for it again. Checked tasks cover this bounded implementation, not full history.
