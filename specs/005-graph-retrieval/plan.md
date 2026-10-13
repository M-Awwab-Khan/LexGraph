# Implementation Plan: Graph retrieval

**Status:** Complete; measured fixed-configuration results and all validation gates recorded. **Spec:** [spec.md](spec.md).

## Constitution check

Reuse accepted provenance/review/date windows, preserve explicit absence, and
exclude U/C text. Date resolution is deterministic and reports assumptions.
Embeddings are the only model-backed retrieval operation. Graph expansion is pure
code over the validated Spec 004 snapshot. Legal citations remain canonical,
reviewed and date-valid; relation evidence is closed atomically. No generation.

## Design and build order

1. Freeze date expectations, source-backed closure fixtures and configuration.
2. Implement deterministic date resolver using sourced instrument dates; full
   dates and explicit parameters take precedence over ambiguous year/range hints.
3. Wrap accepted vector search for provision entry nodes. Reuse document vectors;
   reject graph/index mismatches and exclude relation documents from entry ranking.
4. Expand fixed seeds with bounded deterministic BFS over parent/child and incident
   reviewed relations. Preserve relation direction; track navigation separately.
   Select seed versions first, then atomic relation packages and independent
   neighboring versions within 16 unique evidence units. Return truncated/gap flags.
5. Implement locally hashed query-vector cache, replaceable embedder and JSON CLI.
6. Freeze implementation before live retrieval-only measurements. Use sequential
   embeddings with 3-second pacing, no silent retry; cache enables offline replay.
   Compare flat16, graph16 and seed-only diagnostic with identical vectors.
7. Measure live/reference parity, immutable tables, frozen gold hashes, regressions
   and repeatability. Record acceptance/limitations. Stop before Spec 006.

## Evaluation interpretation

The 37-unit corpus often fits entirely into flat budget 16; graph traversal may
not improve recall over that baseline. Seed-only results demonstrate expansion
mechanics, not equal-final-budget superiority. Distinguish the historical baseline
answer accuracies from these new retrieval-unit scores. Year-only questions default
with an ambiguity warning, rather than select an arbitrary day within an amendment
year. Historical queries use amended-text effect, not operational legal-force
certificates or knowledge-at-time reconstructions.

## Dependencies and artifacts

Existing container-local Postgres/pgvector, verified bundle, frozen vector cache,
50 approved originals, generic Vertex embedding module. No new framework/model
installation or database migration. Ignored query cache/run artifacts contain
query text and vectors; tracked metadata reports contain hashes/IDs/aggregates only.

## Completion

Frozen dates 25/25, approved closures 4/4. Tests: 152 offline, 14 DB; CI
selection 116 passed/8 deselected. Sequential embedding attempts: 47 successes,
three local coverage skips, zero generation/judge calls. Held-out graph recall
69/71, flat16 71/71, seeds 57/71. Two graph misses and unrelated evidence for
dev original/019 remain documented; no post-test tuning. Live/reference parity
and unchanged 14 table fingerprints passed. Zero-call cached replay matches
logical hash 2324bcfcc6134622c0bd33e9b77a59901d5c0ca809627e4f6409483c0dbecfd4.
Spec 006 is unstarted.
