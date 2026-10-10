# Decisions

## ADR 001 — Spec Kit setup (2026-10-10)

The owner installed Specify CLI 1.1.3 and requested that work resume.
Initialized its bundled templates offline with the generic integration and shell
scripts, storing commands in `.specify/commands/`. The workspace's `.codex`,
`.agents`, and `.git` directories are read-only placeholders. Generic integration
avoids writing into them. Codex slash-command registration is not installed.
The command instructions remain available as repository files.

## ADR 002 — Storage (2026-10-10)

The owner selected Postgres + pgvector in this conversation. Spec 001 must use
that choice once the spike establishes its schema and ingestion requirements.
No database has been provisioned yet.

## ADR 003 — Source acquisition gate (2026-10-10)

Shell requests to GitHub and pakistani.org fail DNS resolution in this environment.
Browser inspection can find sources but does not provide their original response
bytes to the local filesystem. Browser-rendered text is not a raw HTML snapshot.
Do not hash a transcription and label it as an original source. Historical
reconstruction and Spec 001 finalization remain blocked on raw acquisition.

## ADR 004 — Ordering and review gates (2026-10-10)

Follow the handoff's concrete first actions: skeleton and constitution, raw
snapshots, spike, drafts of Specs 001 and 002, then stop before Spec 003.
The earlier general request to write Specs 001–003 does not override that explicit
stop point. Do not draft Spec 001 from uncompleted reconstruction.

## ADR 005 — Publication pending (2026-10-10)

The source site reserves rights in HTML presentation. Raw downloads remain local
and ignored by Git pending a publication/licensing decision. This is not a legal
conclusion about redistribution of constitutional text or derived datasets.
Source: https://www.pakistani.org/pakistan/constitution/copyright.html
