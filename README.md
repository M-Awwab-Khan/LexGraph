# LexGraph-PK

Temporal, citation-constrained constitutional Q&A for Pakistan. The repository
has a local Postgres graph, tested ingestion and a deterministic query API.
The evaluation harness, generation/verifier and local research web app are implemented.

Read [handoff](HANDOFF_LexGraphPK.md), [constitution](constitution.md),
[decisions](docs/decisions.md) and [actual spike findings](spikes/history-reconstruction.md).

## Current state — 2026-10-16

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
owner-reviewed dev calibration and held-out judgments. Spec 004 now implements
the accepted deterministic graph query library and CLI, with 85/85 query cases
and 36/36 relation boundary checks passing.
Work one implementation spec at a time. LEGAL-UQA (619 rows) is acquired but quarantined for unknown reviewed
dates/evidence mappings. The owner approved all 50 original gold questions. The
offline harness and generic model boundary pass 19 tests; held-out baseline/control runs and required human reviews are complete.

The owner selected Postgres + pgvector and Spec Kit. Specify CLI 1.1.3 was
confirmed in the prior session. Generic command instructions are in
`.specify/commands/`; automatic Codex slash registration is not configured.
The owner selected generic Gemini/Vertex access and unlimited spending. Vertex
credentials and model settings are copied locally with owner authorization;
live Vertex runs and owner-reviewed failure retries are complete; publication remains open.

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
not a measure of general legal knowledge. No held-out graph-generated answer comparison has run.

The owner reviewed 23 required cases per system and approved two explicit judge
schema corrections. [Results](results/flat-baseline-heldout.json),
[acceptance](docs/flat-baseline-acceptance.json) and
[baseline workflow](docs/flat-baseline.md) preserve run/configuration hashes,
limitations and approval records. Raw answers, vectors, review packs and credentials
remain ignored. Post-run reliability fixes have not replaced or rerun these scores.


## Query the reviewed graph

[Spec 004 query API](docs/graph-query.md) provides dated provision lookup,
amendment history, cross-references, scoped exemptions and structural children.
It uses code and the existing Postgres graph, with no AI calls:

```sh
python3 -m src.graph get_article article/175/clause/3/proviso --as-of 2019-01-07
python3 -m src.graph exemptions article/8 --as-of 2017-01-07
python3 -m src.graph children article/175 --as-of 2017-01-07 --recursive
```

Reviewed absence is distinct from unknown coverage; whole Article 175 and
Article 8 remain unverified. See the query documentation for exact scope and
structural/date limitations. [Sequential retry results](results/flat-baseline-sequential-retry.json)
record the separately owner-approved flat baseline follow-up (81.4% accuracy;
control 11.6%), without replacing the first-run results above. No held-out graph-generated
answer comparison has run. Spec 005 retrieval is now implemented and measured;
Spec 006 implementation and development calibration are in progress.


## Retrieve graph evidence

[Spec 005 graph retrieval](docs/graph-retrieval.md) resolves sourced dates, ranks
three provision seeds using the unchanged vectors, then expands qualified graph
links within a fixed evidence budget. It returns reviewed evidence and metadata.

```sh
.venv/bin/python -m src.retrieval 'What did Article 90 say before the 18th Amendment?'
.venv/bin/python -m src.retrieval 'Which exemptions apply?' --as-of 2017-01-07
```

Held-out required-unit recall: graph **97.2%**, flat16 **100%**. Graph expansion
improves the three-seed diagnostic (**80.3%**) but does not beat full flat retrieval
on this small corpus. All live attempts succeeded, all selected units were dated
correctly, and cached replay used zero model calls. These are retrieval scores;
answer generation/semantic verification were subsequently accepted in Spec 006. See the workflow
for the two incomplete cases and the nonempty-but-unanswerable dev case.

An [expanded evaluation draft](docs/expanded-evaluation.md) adds 120 proposed
source excerpts across 80 articles and 168 new held-out/41 development questions.
The owner approved both review packs, and the [expanded comparison](docs/expanded-retrieval-results.md)
is complete. Graph leads at budgets 4/8; flat leads at the primary budget 16
(97.2% recall versus graph's 89.9%). The original benchmark remains unchanged.

The [Spec 005 directed-retrieval follow-up](docs/directed-retrieval.md) now handles
named targets and fills disconnected context from vector search. On a separately
approved fresh panel, primary-budget recall is **95.7% directed**, **94.9% routed
flat**, **90.6% plain flat**, and **80.9% graph v1**. Those frozen scores retain
one evaluation-only numeric-order failure; its independent zero-call diagnosis
is reported separately. See [fresh results](docs/directed-fresh-results.md).
Generation and citation-support verification are implemented under Spec 006;
development calibration and both held-out judgment reviews are owner-approved; Spec 006 is accepted with measured provider failures and limitations.

The [complete benchmark comparison](docs/benchmark-comparison.md) collects all
answer/retrieval panels, budgets, development candidates and conditional audits,
with exact fractions and source-file hashes. Different panels remain separate.

## Generate and verify cited answers

[Spec 006 generation and verifier](docs/citation-generation.md) adds canonical
claim citations, deterministic ID/date/source checks and separate semantic support
assessment. Only passed claims become answer prose; rejected claims retain visible
flags. New answer benchmarks require development calibration and human judgment
review. Existing retrieval/baseline scores remain unchanged.

```sh
.venv/bin/python -m src.generation "What does Article 10A provide?" --as-of 2025-11-21
.venv/bin/python scripts/run_generation_evaluation.py --split dev
```

## Research web app

[Spec 007 local workspace](docs/research-web.md) provides dated Q&A, exact citation inspection, visible withheld claims and deterministic article history. It uses the existing reviewed snapshots and frozen generation/verifier. Source browsing needs no model or database; live Q&A uses the configured local Postgres and Vertex runtime.

```sh
# Terminal 1, repository root
.venv/bin/python -m src.api --port 8000

# Terminal 2
cd web
npm ci
npm run build
npm start
```

Open http://127.0.0.1:3000. Publication is not configured; raw sources and model responses stay local. See the [startup and verification guide](docs/research-web.md) and [acceptance record](docs/research-web-acceptance.json).
