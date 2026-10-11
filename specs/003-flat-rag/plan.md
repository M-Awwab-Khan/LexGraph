# Implementation Plan: Flat-RAG baseline

**Branch:** 003-flat-rag | **Spec:** spec.md

## Technical context

Python 3.12, isolated venv, LangChain Google integration v4+, replaceable embedding
protocol, exact cosine pgvector ranking in existing local Postgres. Immutable
local artifacts under data/processed/baseline/ and results/runs/. Offline pytest
and CI exercise injected fake clients; live SDK versions are pinned separately.

## Constitution check

Evidence-only flat generation; explicit dated review scope; all claims cite supplied
chunk IDs mapped to reviewed graph evidence. Invalid outputs are flagged. The
research control remains isolated. No new gold/text approval is inferred; no
source or paid results invented. Spec 002 report gate was satisfied and the owner
explicitly authorized Spec 003. No graph traversal is implemented.

## Build order

1. Freeze spec/plan/tasks and branch. Create isolated SDK environment; probe chat
   and embeddings with sanitized failure logging and no credential values.
2. Build deterministic corpus/chunks, replaceable embeddings/cache and immutable
   pgvector index, with meaningful offline tests and live/reference parity.
3. Implement schema-constrained cited generation and no-retrieval adapters.
4. Connect raw judged outputs to harness, freeze run manifests, generate dev
   calibration pack and request concrete human review while completing docs/tests.
5. After calibration approval, execute frozen held-out systems and request the
   prescribed human review. Report pending requirements if approvals/access are
   not available; never label provisional results human-reviewed.

## Validation

Independent chunk/hash/date/cosine/schema/citation failure tests; original harness
regression; live connectivity and Postgres parity; dev and held-out reports with
exact source/index/model/prompt hashes. One question group stays in one split;
held-out outputs never guide implementation tuning.

## Completion

All acceptance criteria are recorded in docs/flat-baseline-acceptance.json. First
held-out runs and required human review are complete; provider failures remain
in denominators. Subsequent reliability fixes are distinguished from d58dbdc
first-run results and have not been rerun against held-out questions.
