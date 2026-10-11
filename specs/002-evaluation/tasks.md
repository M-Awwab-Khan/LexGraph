# Tasks: Evaluation set and harness

**Status:** Offline implementation complete; owner approved all 50 original gold
cases. Model-backed comparisons and human judge calibration await later adapters.

- [x] T001 Review spec and accepted graph coverage/identities.
- [x] T002 Acquire pinned author-associated LEGAL-UQA and license metadata.
- [x] T003 Normalize 619 rows; reconcile author duplicates and edition limitations.
- [x] T004 Author 50 dated original cases with claims and evidence.
- [x] T005 Record exact owner gold approval; validate all 50 hash pins.
- [x] T006 Freeze grouped split and synthetic smoke cases with hashes/seed.
- [x] T007 Implement common adapters and immutable run/output contracts.
- [x] T008 Implement ID/membership/date/gold checks and invalid fixtures.
- [x] T009 Implement denominators, N/A rules, failures and fixture adapters.
- [x] T010 Run deterministic smoke and repeat equivalence checks.
- [x] T011 Define rubric/human protocol; record generic Gemini/Vertex and unlimited budget.
- [x] T012 Record SC-001–007 offline acceptance and report before Spec 003.

Conditional later work: verify configured Vertex models/credentials against the live SDK, calibrate
judge on dev, execute real adapters and log the required human sample. SC-007 is
not exercised because no real evaluation ran. All 619 benchmark rows stay
quarantined pending reviewed dates/evidence mappings. See docs/evaluation.md.
