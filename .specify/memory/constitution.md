# LexGraph-PK Constitution

## Core Principles

### I. Evidence-only answers

The model MUST NOT answer a legal question without retrieved graph evidence.
If evidence is missing, the system MUST say so.

### II. Citation integrity

Every citation MUST resolve to a graph node ID supplied to the model and valid
at the query's `as_of` date. Unverifiable claims MUST be flagged, never silently kept.

### III. Temporal by default

Every query MUST resolve against an `as_of` date, defaulting to today.
Nothing queries an article without a date. Answers MUST state any assumed date.

### IV. Provenance on all text

Every stored article or clause version MUST record its source URL or amendment
act and a `verified` flag. Reconstructed historical text MUST remain
`verified: false` until a human confirms it.

### V. No invented law

The agent MUST NOT fabricate, paraphrase into existence, or fill in constitutional
text, amendment wording, or dates. If a source is missing, stop the affected work
and ask the owner. Unknowns MUST remain explicitly unknown.

### VI. Every feature ships with an eval

Acceptance criteria MUST include measurable checks. Specs and evals precede
implementation. Benchmark results MUST report failures honestly.

### VII. Deterministic core

Graph queries for articles, history, cross-references, exemptions, and children
MUST be pure code with unit tests and no LLM calls.

### VIII. Reproducibility

Ingestion MUST be a rerunnable pipeline from raw sources to graph. Raw sources
MUST be snapshotted, hashed, and never edited. Derived artifacts MUST identify
the source snapshots and processing version used.

## Scope and Constraints

The corpus is the Constitution of Pakistan (1973), in English, its amendments,
and explicit Schedule exemptions. Case law is an unpopulated extension point.
Other statutes, general conflict reasoning, Urdu generation, voice, and enterprise
authentication are outside v1. The product is informational and educational;
its UI MUST carry a not-legal-advice disclaimer.

Historical coverage MUST describe only the intervals supported by sources and
human verification. Publication requires a recorded source licensing decision.
Providers for generation and embeddings MUST be replaceable; no keys are committed.

## Development Workflow and Quality Gates

Complete the data feasibility spike before finalizing Spec 001. Work one spec
at a time, and do not implement the next spec before the current acceptance
criteria and evals pass. Draft Specs 001 and 002 after the spike, then report to
the owner before starting Spec 003, as required by the handoff's first actions.
Later specs depend on learning from earlier work.

Record judgment calls in `docs/decisions.md`. Gold answers requiring legal
judgment and reconstructed historical versions require owner review. Keep commits
small when repository metadata is writable. CI will run backend unit tests and
an eval smoke subset when those are implemented under their specifications.

## Governance

This constitution adopts the eight principles supplied by the owner in
`HANDOFF_LexGraphPK.md`, section 6. It governs specs, plans, tasks, and implementation.
Reviews MUST check compliance with all principles and relevant acceptance gates.
Changes to the principles require owner approval and a recorded decision.
Use semantic versioning: major for incompatible governance changes, minor for
new principles or material expansions, and patch for clarifications.

`constitution.md` is authoritative. `.specify/memory/constitution.md` is an exact
mirror for Spec Kit; update both together and check that their bytes match.

**Version**: 1.0.0 | **Ratified**: 2026-10-10 | **Last Amended**: 2026-10-10
