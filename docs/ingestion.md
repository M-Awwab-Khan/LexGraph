# Scoped ingestion — Spec 001

Owner approval: [hash-pinned review](reviews/owner-2026-10-10.json).
The pipeline reads the frozen acquisition inventory, validates raw hashes and
sizes, parses current HTML and derives reviewed scopes from pinned spike output.
No LLM or external request runs during ingestion. Original candidates remain
Tier C; general current display is Tier U. Only 7 Tier A and 18 Tier B versions
are verified/evaluation eligible. Textually absent temporary provisions have
explicit absent-state versions; their empty text is not an invented legal passage.

## Representation and schema

Raw bytes are preserved independently. HTML uses its recorded charset and strict
decoding. Beautiful Soup extracts body paragraphs and table cells, collapses
whitespace, removes superscript reference markers and excludes publisher note
rows. Publisher brackets remain in general current display. Approved history
retains the pinned spike representation, including known publisher punctuation
artifacts; no fresh correction is silently approved. All versions retain source
URL, hash and source locator. A locator may identify a section rather than a byte
offset. Scanned Gazette text is a reviewed transcription; OCR is not silently
promoted to reviewed text.

`node` stores provision identities and parent links (CONTAINS); `text_version`
links identities to text (HAS_VERSION) and chronological predecessors
(SUPERSEDES). Immutable source acquisitions, human reviews, operations, dated
amendment instruments, AMENDS links and qualified temporal relations are separate
tables. SQL checks hashes, provenance, non-overlap, predecessor order, cycles,
foreign keys, approved scope and instrument dates. Python checks the bundle
before SQL loads it in one transaction. pgvector is enabled; embeddings are absent.

## Approved coverage

- Article 6/90: Apr 18, 2010 predecessor and Apr 19, 2010 successor demo days.
- Article 175(1): Apr 19, 2010 to Nov 22, 2025 exclusive, with reviewed 2011
  and 2025 changes; includes its attached explanation, excludes clause 3.
- Article 175(3) proviso and First Schedule part I/sub-part III entries 6–9:
  absent-state baseline on Jan 6, 2015; 2015 wording to Jan 7, 2017;
  entries 6–7 and different 2017 proviso to Jan 7, 2019; scoped absent states
  after sunsets through Nov 22, 2025 exclusive. Entries 8–9 expire in 2017.
- Six EXEMPTS edges retain Article 8(1)/(2) scope and each entry qualification;
  six REFERS_TO edges link the reviewed proviso to the contemporary entries.
- Article 8 and older whole-article history stay unverified; no evaluation gold
  may require their wording as independently reviewed evidence.

These are amended-text coverage windows, not operational legal-force claims.
Outside them the evidence is unknown. No currentness certificate for 2026 exists.

## Local database

The running container is `lexgraph-pk-db`; database `lexgraph_pk`, user
`lexgraph`, volume `lexgraph-pk-data`. The initial exploratory database `lexgraph`
was preserved. A clean reproduction is stored separately in `lexgraph_pk_repro`.
No ports are published. For a new installation with no existing container:

```sh
docker run -d --name lexgraph-pk-db --label com.lexgraph.project=LexGraph-PK -e POSTGRES_USER=lexgraph -e POSTGRES_DB=lexgraph_pk -e POSTGRES_HOST_AUTH_METHOD=trust --mount type=volume,source=lexgraph-pk-data,target=/var/lib/postgresql/data pgvector/pgvector@sha256:be400b50812ab2cc908ed78593fda2e51e3b45fe774fa637f1c7b16e68531d95
python3 -m src.ingest.pipeline
python3 -m src.ingest.load --migrate
python3 -m pytest tests/test_source_spike.py tests/test_ingestion.py -q
docker exec lexgraph-pk-db createdb -U lexgraph lexgraph_pk_repro
LEXGRAPH_DB_TESTS=1 python3 -m pytest tests/test_postgres_ingestion.py -q
```

Create the reproduction database only once. Database tests also work when it
already contains the same bundle. Trust auth is restricted to this local container;
this setup is not a deployment configuration. Runtime image and extension versions
are recorded in validation. Dependencies are in `requirements-spike.txt`.

## Acceptance gaps

All 308 displayed article IDs and seven linked schedules are structurally
represented. Full current primary-edition reconciliation remains pending;
clauses of Articles 63, 260 and 274 are quarantined after duplicate labels.
Preamble/Annex and full arbitrary instrument/status/operation handling remain
incomplete. The missing emergency proclamation remains recorded, with no affected
operational reconstruction. Spec 001 is not complete; do not begin Spec 002
implementation or Spec 003 until its acceptance gaps are resolved.
