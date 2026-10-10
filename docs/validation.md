# Validation — 2026-10-10

## Current source-spike validation

- Git initialized successfully; initial scaffold commit `2f8e8c8` exists.
- Original constitution index acquisition succeeded (HTTP 200), with its original
  21,479 bytes and SHA-256 recorded in the spike and source inventory.
- 152 snapshot manifests covering 152 URLs revalidate against original bytes,
  sizes and SHA-256. Total response bytes: 9,056,198. All remain unverified.
- Bounded linked-source traversal completed: 144 successes, one recorded 404,
  zero pending discovered links. Exit status 1 correctly exposes the failed link.
  This is not a corpus-completeness or currentness certificate.
- Current-display inventory scan: 33 part/chapter pages, 308 distinct displayed
  article identifiers, including omitted/lettered provisions. No ingestion claimed.
- Required primary 4th, 5th, 21st, 23rd and 27th Gazettes and official 2025
  consolidation acquired; source hashes/URLs are in `docs/source-inventory.json`.
- Offline reconstruction rerun produced 21 article text candidates and three
  scoped temporary First Schedule events. Source locators, limitations and
  `verified:false` are retained. Human-verified versions remain zero.
- Latest successful rerun: 09:53:55–09:53:58 UTC; command elapsed 2.52 seconds.
  Per-article CPU/wall execution measurements are stored in the local candidate
  JSON; these do not estimate human legal review effort.
- `python3 -m pytest tests/test_source_spike.py -q`: **8 passed in 0.29s**.
  Tests cover exact original bytes/provenance, distinct preserved snapshots,
  failed downloads, bounded links, absent/ambiguous amendment preconditions,
  corrupted-source rejection, missing required source stop, source selection by
  retrieval time, and real-candidate provenance/selected temporal checks.
- Python 3.12, Beautiful Soup 4.13.4, pytest 8.3.5 and system `pdftotext` were
  already available. No packages or database were provisioned.
- Root constitution and `.specify/memory/constitution.md` remain byte-identical.
- `git check-ignore` confirms raw bytes and generated legal-text review artifacts
  are excluded. Git whitespace validation passed.

## Prior scaffold checks (historical)

Specify 1.1.3 and generic Spec Kit initialization were confirmed in the previous
session. Isolated synthetic snapshot checks passed then. That session's DNS/Git
blockers are superseded by the successful acquisition/initialization above.

## What has not been validated

No human approval of wording/dates, full Schedule history, continuous legal-force
history, primary-source reconciliation of the full current corpus, production
parser, Postgres schema or graph invariants. Specs 001 and 002 are drafts and their
acceptance checks have not run. No LEGAL-UQA dataset acquisition, original gold
approval, evaluation harness, model/provider configuration or benchmark scores.
Spec 003 and all later features remain unstarted.
