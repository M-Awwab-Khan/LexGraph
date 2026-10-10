# LexGraph-PK

Temporal, citation-constrained constitutional Q&A for Pakistan. This repository
is at the scaffolding and data feasibility stage; no QA application or graph exists.

Read [the handoff](HANDOFF_LexGraphPK.md), [constitution](constitution.md),
[decisions](docs/decisions.md), and [spike status](spikes/history-reconstruction.md).

## Setup and current state

Specify CLI 1.1.3 is installed. Spec Kit templates, shell scripts, workflow, and
command instructions are under `.specify/`. Its generic integration stores
instructions under `.specify/commands/` because `.codex/` is read-only here.
Automatic Codex slash-command registration has not been configured.

The owner selected Postgres + pgvector. LLM provider/budget, verified historical
coverage, publication, and source licensing remain open. No provider is configured.

The data spike is blocked: shell DNS prevents downloading original source bytes.
Browser inspection alone does not satisfy the snapshot requirement. Specs 001
and 002 will be drafted after the spike; Spec 003 requires the handoff review stop.

## Snapshot a source

The acquisition utility uses Python 3's standard library:

```sh
python3 scripts/snapshot_source.py https://www.pakistani.org/pakistan/constitution/
```

Each successful acquisition creates a separate directory in `data/raw/` with
`source.bin` (original response bytes) and `manifest.json` (URLs, UTC acquisition
time, SHA-256, size, HTTP metadata, and `verified: false`). It preserves earlier
snapshots. Download failures return a nonzero exit code and create no snapshot.
The index must be followed by snapshots of its linked source documents.

Raw source files stay local and are ignored by Git pending publication review.
The source site's HTML rights statement is recorded in the decisions document.

## Repository limitations

The existing `.git/` is an empty read-only placeholder, so Git cannot recognize
this as a repository or create commits here. Files are saved in the workspace;
the requested initial commit remains pending writable repository metadata.
