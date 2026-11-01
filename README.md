# LexGraph-PK

Temporal, citation-constrained constitutional Q&A for Pakistan. The repository
has a local Postgres graph, a tested ingestion pipeline and two approved specs.
The offline evaluation harness is implemented; a QA application remains to build.

Read [handoff](HANDOFF_LexGraphPK.md), [constitution](constitution.md),
[decisions](docs/decisions.md) and [actual spike findings](spikes/history-reconstruction.md).

## Current state — 2026-10-11

Shell downloads work. Git is initialized and the initial scaffold is committed.
152 original source snapshots are retained locally with SHA-256 and provenance,
including linked constitutional chapters, schedules, amendments/orders and primary
Gazette PDFs. [Acquisition inventory](docs/source-inventory.json) records one 404
and 308 displayed article identifiers, including lettered/omitted provisions. Primary reconciliation now covers
329 identifiers: 312 HTML entries and 17 inactive primary-only entries.
These counts do not establish complete current or historical legal coverage.

The bounded spike generated 21 article text candidates and three events for
temporary First Schedule entries. The owner approved a bounded Tier A/B subset; ingestion derives **25 reviewed
versions**. Older predecessors and Article 8 remain unverified context.
Local review artifacts are in `data/processed/spike/`; raw and derived source files
are ignored pending publication/licensing review. Conflicting dates, retained
expired text, incomplete transcriptions and revival dates are documented.

[Spec 001](specs/001-schema-ingestion/spec.md) and
[Spec 002](specs/002-evaluation/spec.md), are owner-approved. Spec 001 is implemented and accepted for the bounded approved scope and
reconciled current structural inventory. **Spec 003 is implemented and accepted for the bounded baseline**, including
owner-reviewed dev calibration and held-out judgments. Spec 004 has not started. Work one implementation spec at
a time. LEGAL-UQA (619 rows) is acquired but quarantined for unknown reviewed
dates/evidence mappings. The owner approved all 50 original gold questions. The
offline harness and generic model boundary pass 19 tests; held-out baseline/control runs and required human reviews are complete.

The owner selected Postgres + pgvector and Spec Kit. Specify CLI 1.1.3 was
confirmed in the prior session. Generic command instructions are in
`.specify/commands/`; automatic Codex slash registration is not configured.
The owner selected generic Gemini/Vertex access and unlimited spending. Vertex
credentials and model settings are copied locally with owner authorization;
live-provider verification and publication remain open.

## Repeat the source experiment

The snapshot utility uses Python 3's standard library:

```sh
python3 scripts/snapshot_source.py https://www.pakistani.org/pakistan/constitution/
python3 scripts/acquire_constitution.py
python3 scripts/reconstruct_spike.py
python3 -m pytest tests/test_source_spike.py -q
```

The bounded crawler inventories same-site constitutional HTML, including proposals
and commentary; a successful download does not classify enactment. Its recorded
404 makes the acquisition command return nonzero. External primary PDF URLs are
listed in the inventory and must be snapshotted separately. Reconstruction reads
local sources and fails on missing documents, ambiguous operations or bad hashes.
It needs `beautifulsoup4` and `pdftotext`; tests need pytest (see
[spike requirements](requirements-spike.txt)). System tools were already available.

Each standalone acquisition creates a new `data/raw/snapshot-*` containing
original `source.bin` and `manifest.json`. Earlier snapshots are preserved. The
experiment selects the latest retrieved snapshot per URL, records exact hashes
in every candidate, and leaves all candidates `verified:false`. It is a bounded
research script, not the production ingester or legal verification procedure.

## Run the scoped ingestion

See [ingestion and coverage](docs/ingestion.md) for database setup, normalization,
review policy, acceptance evidence and known source quarantines.

```sh
python3 -m src.ingest.pipeline
python3 -m src.ingest.load --migrate
python3 -m pytest tests/test_source_spike.py tests/test_ingestion.py -q
```

The loader uses container-local `psql` in `lexgraph-pk-db`, database
`lexgraph_pk_v2`; no database port is published. Raw and generated text stay ignored.
[Acceptance evidence](docs/ingestion-acceptance.json) and known source quarantines
are documented. Spec 002 offline implementation is complete; Spec 003 baseline is accepted; see [baseline workflow](docs/flat-baseline.md). See
[evaluation workflow](docs/evaluation.md) for acquisition, approval, split,
fixture checks and remaining model-run dependencies.


## First held-out baseline results

43 original test questions per system; seven dev cases were excluded. Flat-RAG
accuracy: **67.4%** (58/86 rubric points). Closed-book control: **11.6%** (10/86).
Eight flat attempts failed with HTTP 429; one control attempt failed with HTTP
504. All failures remain in denominators. Flat gold-claim citation completeness
is 45.2%; retrieval recall is 85.9%. These are bounded evidence/verification tasks,
not a measure of general legal knowledge. No graph comparison has run.

The owner reviewed 23 required cases per system and approved two explicit judge
schema corrections. [Results](results/flat-baseline-heldout.json),
[acceptance](docs/flat-baseline-acceptance.json) and
[baseline workflow](docs/flat-baseline.md) preserve run/configuration hashes,
limitations and approval records. Raw answers, vectors, review packs and credentials
remain ignored. Post-run reliability fixes have not replaced or rerun these scores.
