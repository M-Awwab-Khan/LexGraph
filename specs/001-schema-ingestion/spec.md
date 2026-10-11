# Feature Specification: Constitutional schema and ingestion

**Feature Branch:** `001-schema-ingestion`
**Created:** 2026-10-10
**Status:** Owner approved; implemented for bounded scope; acceptance report completed
**Input:** HANDOFF_LexGraphPK.md, constitution 1.0.0, Step 0 findings.

## User Scenarios & Testing

### User Story 1 — Audit a source and its coverage (P1)

As a reviewer, I can trace every imported text and date to immutable source bytes
and see missing sources, conflicting evidence, and omitted provisions.

**Independent test:** import the inventory, resolve each locator to a hashed
snapshot, and produce a coverage/discrepancy report without a model or database.

**Acceptance scenarios:**
1. Given a successful acquisition, importing it preserves original bytes and
   records requested/resolved URLs, UTC retrieval time, SHA-256, HTTP metadata.
2. Given a broken link, unknown enactment status, incomplete act transcription,
   or conflicting date, ingestion reports the gap and stops that affected
   reconstruction. No unknown is substituted with an inferred legal fact.
3. Given proposed Ninth/Eleventh/Fifteenth amendment documents, no enacted
   amendment or legal-force interval is created without enactment evidence.

### User Story 2 — Load constitutional hierarchy faithfully (P1)

As a developer, I can ingest current-source structure without confusing legal
text with navigation, publisher annotation, or historical text in footnotes.

**Independent test:** compare parser output with a frozen source inventory and
owner-reviewed structural fixtures, including Article 7's unusual location,
Article 175B–175L, omitted provisions, schedules and repeated item numbers.

**Acceptance scenarios:**
1. Every in-scope inventory provision has one stable structural identity and
   parent; letter suffixes survive. Displayed omitted provisions are represented
   as omitted, not active text. Unknown headings are flagged for review.
2. Article 90's historic footnote rows never become duplicate current articles.
3. Article 8's exemption scope preserves Schedule part/sub-part/entry, qualifiers
   and target clauses; 2017 entry 7 is not a blanket exemption for an entire law.
4. The official/HTML Article 175 conflict remains explicit; the expired proviso
   is not loaded as valid today based on its presence in a display.

### User Story 3 — Inspect bounded historical versions (P2)

As a reviewer, I can inspect an amendment-driven candidate and approve wording,
source dates and the coverage window before it becomes verified evidence.

**Independent test:** regenerate the approved subset from frozen raw bytes and
operation records and compare with signed review fixtures.

**Acceptance scenarios:**
1. A new reconstructed version begins `verified:false`. An agent cannot mark it
   verified. Approval records reviewer identity, review timestamp and evidence.
2. A failed replacement precondition stops the affected chain; no fuzzy repair
   silently changes legal wording. Amendment text and operation are retained.
3. The 23rd Amendment stores March 30, 2017 assent separately from January 7
   deemed effect, and tracks expiry independently. No continuous extension of
   the different 21st wording is assumed.
4. A query date outside approved temporal coverage produces an explicit unknown;
   earliest known text is not extrapolated indefinitely backwards.

## Edge Cases

Whole-article substitutions; insert/omit/renumber; global terminology operations;
repeated entry numbers under distinct Schedule sub-parts; retroactivity; revival;
expiry restoring an earlier text; changed qualifiers; repealed provisions;
ambiguous dates/precision; bracketed legal text versus publisher markup; scanned
Gazette OCR errors; identical text in disjoint windows; P.O. amendment versus
revival dates; suspension/invalidated-order periods not certified by the subset.

## Requirements

- **FR-001:** Use Postgres + pgvector as selected by the owner. This spec defines
  and loads structural/temporal data; it does not implement similarity retrieval.
- **FR-002:** Store immutable SourceSnapshot metadata and original bytes locally;
  retain all acquisitions and validate hashes before parsing. Redistribution
  is separately gated; ingest reproducibility must not require committing HTML.
- **FR-003:** Separate provision identity, immutable text representation,
  temporal validity, source assertions, operation records and human review.
- **FR-004:** Do not assume 280 sequential articles, 27 enacted numbered acts,
  currentness from acquisition date, or that index links form a complete corpus.
  The spike's 308 displayed identifiers are a frozen discovery expectation only.
- **FR-005:** Record original text encoding, exact raw locator and normalized
  representation. Every normalization is documented and rerunnable; keep
  publisher notes out of operative text while retaining them as source evidence.
- **FR-006:** Every stored text version and legal date assertion must resolve to
  one or more snapshot hashes and section/note/page locators. Retain conflicting
  assertions rather than overwriting them with a guessed resolution.
- **FR-007:** Amendment instruments include numbered acts and relevant orders;
  distinguish enacted, proposed, repealed, disputed and unknown statuses.
  Store title, act/order number, assent, publication, commencement, deemed effect,
  expiry rule and per-operation effective date with provenance and precision.
- **FR-008:** Use half-open date ranges `[valid_from, valid_until)` only after
  the boundary and its meaning are reviewed. Unknown bounds are coverage gaps,
  not unbounded validity. Retrieval time never supplies a legal effective date.
- **FR-009:** Separate amended-text history from operational legal-force status.
  No operational certificate across suspensions, revival or invalidated orders
  is inferred from text substitution. Unresolved dates block temporal answers.
- **FR-010:** Each non-earliest version has a predecessor and dated change event;
  expiry/revival events can restore earlier text in a new interval. Reject
  overlaps, cycles, dangling endpoints, unsourced operations, and duplicate
  identities. Different qualified Schedule relations may legitimately coexist.
- **FR-011:** Scoped EXEMPTS and REFERS_TO relations are themselves temporal and
  sourced. Preserve Article 8(1)–(2) scope and Article 175 proviso conditions.
  Resolve statutory references as ScheduleEntry metadata, not a new statute corpus.
- **FR-012:** Re-running on the same hashes/operations produces the same stable
  IDs, text hashes, relations and coverage manifest without duplicate DB rows.
  Failure must not publish a partially reconstructed chain as complete coverage.
- **FR-013:** All historical candidates remain unverified until explicit human
  approval. Keep incomplete/conflicted candidates quarantined from ordinary QA.
- **FR-014:** Implement the core in deterministic Python and SQL; no model calls.
  Reserve CaseLaw type with zero populated records; do not ingest precedent.

## Key Entities — implemented schema

| Entity | Required meaning and evidence |
| --- | --- |
| Part, Chapter, Schedule | Stable hierarchy identity; sourced label; display order |
| Article, Clause | Stable lettered/nested identity; parent and explicit status |
| ScheduleEntry | Schedule/part/sub-part/item identity; independent text and validity |
| ArticleVersion, ClauseVersion, ScheduleEntryVersion | Text/hash, reviewed date range, provenance, verified flag |
| Amendment / instrument | Act or order; enactment classification; independently sourced dates |
| AmendmentOperation | Exact amending passage, target, ordinal, operation, precondition, source locator |
| ChangeEvent | Amendment, expiry, revival or restoration; boundary evidence and predecessor |
| SourceSnapshot / source assertion | Immutable bytes/hash/URLs and precisely located assertion |
| Coverage / Review / Discrepancy | Approved scope, gaps, reviewer sign-off and unresolved evidence |
| CaseLaw | Reserved only; unpopulated |

CONTAINS, HAS_VERSION, AMENDS, SUPERSEDES, REFERS_TO and EXEMPTS retain the
handoff semantics. SUPERSEDES refers to chronological versions, not just unique
text hashes. Every amendment edge points to an operation record and dated
instrument; expiry uses an explicit event linked to its authorizing instrument.
Clause versions are materialized independently for the approved Article 175(1)
scope; unreviewed whole-article display/context versions have no dated validity.
Change events and source classifications remain separate from legal text.

## Success Criteria

- **SC-001:** 100% of acquired in-scope snapshot hashes/lengths revalidate; every
  legal text/date assertion has a resolvable locator. Required missing sources
  produce zero reconstructed records for the affected chain beyond the gap.
- **SC-002:** Frozen current-display inventory reconciles all initially discovered
  article identities, discovered multi-letter gaps and primary-only inactive entries,
  and all linked current/removed schedules; every discrepancy
  is classified. This count is reviewed against the primary edition, not a
  permanent constitution-size constant. Zero navigation/footnote duplicates.
- **SC-003:** 100% of the owner-approved historical fixtures match the approved
  wording and date windows; zero verified flags without signed reviews.
- **SC-004:** SQL and Python checks show zero overlaps, cycles, dangling IDs,
  unsourced operations or missing predecessor links in the approved subset.
  Run boundary-day cases around 2010 changes and 2015/2017/2019 temporary events.
- **SC-005:** Two clean imports and one repeat import produce identical logical
  manifests and stable IDs, with unchanged row counts on the repeat import.
- **SC-006:** Mutated hash, missing act, ambiguous replacement, proposed act,
  conflicting effective date and incomplete coverage fixtures fail explicitly;
  zero unsupported dates/text are emitted as verified evidence.

## Assumptions and open review gates

The owner approved both specs and exact reconstructed wording/dates on
2026-10-10. The hash-pinned review is in `docs/reviews/owner-2026-10-10.json`.
Tier A: Article 6/90 around the 2010 amendment and Article 175(1) in 2010,
2011 and 2025. Tier B: Article 175(3) proviso and temporary Schedule entries
across 2015–2019. Tier C: 1973/1976/1985 predecessors and Article 8 remain
unverified context and are excluded from evaluation, overriding the general
wording approval. See `docs/ingestion.md` for exact bounded coverage.
Postgres + pgvector is running locally. Primary structural reconciliation covers
329 identifiers: 312 HTML displays plus 17 inactive primary-only entries. Current
wording remains unverified; source ambiguities are classified and quarantined.
See `docs/ingestion-acceptance.json` for scoped acceptance evidence. Spec 002 implementation and
Spec 003 remain unstarted. Provider/budget and publication remain open.
