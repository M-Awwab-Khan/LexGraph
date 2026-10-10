# Scaffold validation — 2026-10-10

- `specify --version`: 1.1.3.
- `specify check`: CLI ready; Codex CLI available.
- Generic initialization completed successfully using bundled offline assets.
- Constitution mirror bytes equal the root constitution.
- Snapshot utility passed an isolated synthetic response check for exact byte
  preservation, SHA-256, byte length, source URL provenance, and `verified: false`.
- Repeated acquisition creates distinct snapshots and preserves the earlier bytes.
- Simulated download failure propagates and creates no raw output directory.
- Actual constitution download failed with temporary DNS resolution failure.
  `data/raw/` contains only its placeholder; no acquisition is claimed complete.
- Git status cannot run because `.git/` is an empty read-only placeholder.

Synthetic checks used temporary files and mocked HTTP responses, with no legal
text. They validate scaffold behavior, not ingestion or historical correctness.
No graph acceptance checks or benchmark runs have occurred.
