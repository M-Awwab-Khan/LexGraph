# Step 0 — Historical reconstruction feasibility

**Status:** bounded experiment completed; owner approved the scoped Tier A/B
wording/dates and Specs 001/002 on 2026-10-10.
**Date:** 2026-10-10. Original spike candidates remain unverified. Production
ingestion derives 25 reviewed Tier A/B versions from the owner approval;
Tier C remains unverified and excluded from eval.
The experiment is sufficient to draft Specs 001 and 002. It does not certify full
article histories, continuous legal operation, or current-text correctness.

## Acquisition and reproducibility

Shell acquisition succeeded. Git was initialized and the saved scaffold committed
as `2f8e8c8`. The initial index was retrieved at 09:31:47 UTC:
SHA-256 `1f7f9f261d8f9a7c5c662563ff92af8e5c019d934659574dee95198cfdfe3210`.

There are **152 immutable snapshots of 152 URLs, 9,056,198 response bytes**:
144 linked same-site documents and eight National Assembly PDF URLs, including
www/non-www acquisitions of the same two Gazette documents. Each snapshot has
original bytes, acquisition metadata and a SHA-256; `verified:false` records that
acquisition is not legal verification. [Inventory](../docs/source-inventory.json)
contains URLs and hashes without reproducing source HTML.

The inventory includes 33 current-display part/chapter pages, preamble, annex,
five displayed schedules, removed Sixth/Seventh Schedules, numbered amendment
transcriptions, proposed bills, commentary, and linked orders. A bounded display
scan found **308 distinct article identifiers**, including omitted provisions and
letter suffixes. This is a discovery count, not 308 operative articles or proof of
complete coverage. Article 7 occurs above the Chapter 1 heading on `part2.ch1.html`.

The index claims incorporation through the 27th Amendment; the official
[2025 consolidation](https://www.na.gov.pk/uploads/documents/6926e060076ed_467.pdf)
also labels itself through that amendment. Exhaustive change reconciliation and
currency beyond the edition cutoff remain unperformed. No assumption of 280
sequential articles or 27 enacted numbered amendment documents is acceptable.
The Ninth, Eleventh and Fifteenth amendment links include proposals, not evidence
of enactment. The index's 22nd–27th descriptions have no act links.

One discovered URL returned 404:
`https://www.pakistani.org/pakistan/constitution/post_03nov07/proclamation_of_emergency_20071103.html`.
Its original bytes are unavailable; an error is recorded and no successful
snapshot is claimed. Any reconstruction requiring that proclamation is stopped.
The four textual experiments below do not depend on inventing its contents;
certification of operation during that emergency remains outside their coverage.

Commands (run from repository root):

```sh
python3 scripts/acquire_constitution.py
python3 scripts/reconstruct_spike.py
python3 -m pytest tests/test_source_spike.py -q
```

The acquisition script follows only same-site constitutional HTML links, capped
at 250 pages, and distinguishes discovery from enactment. It returns nonzero
when a link fails. Reuse checks existing hashes; new standalone acquisitions
preserve old snapshots. External Gazette PDFs were separately snapshotted with
`scripts/snapshot_source.py`; exact URLs are in the inventory. The non-www host
was slow; the www host worked. The experiment needs Beautiful Soup 4.13.4 and
`pdftotext`; the 21st Amendment scan has no extracted text and was visually read.

## Review artifacts and scope

`data/processed/spike/candidates.json` contains **21 normalized article text
candidates and three temporary First Schedule events**. Each candidate includes
source URL, snapshot hash, exact note/section/page locator, operation, textual
change date, predecessor, limitations, `verified:false`, and `publishable:false`.
Full source pages and PDF text extractions are beside it for local review.
Derived excerpts and raw HTML remain ignored by Git pending publication review.

Candidate identifiers beginning `spike:` are experimental review IDs, not graph
node IDs. Dates are `text_change_date`, deliberately not certified `valid_from`.
Whitespace and publisher amendment brackets are removed only in selected passages;
source spelling, missing punctuation and incomplete headings remain review issues.
Agent transcriptions from Gazette scans are explicitly identified. No LLM was
used and no missing passage was filled from memory.

## Article 6 — suitable, including a recent change

Four candidates: commencing-day baseline, 1985 terminology substitution,
2010 changes, and 2025 insertion. Sources:

- [Part I](https://www.pakistani.org/pakistan/constitution/part1.html), Article 6,
  notes #11–15: predecessor clause (1), insertions, and terminology history.
- [P.O. 14/1985](https://www.pakistani.org/pakistan/constitution/orders/po14_1985.html),
  Schedule item 1: global substitution of Parliament terminology.
- [18th Amendment](https://www.pakistani.org/pakistan/constitution/amendments/18amendment.html),
  section 4(i) substitutes clause (1); 4(ii) inserts collaboration wording in
  clause (2); 4(iii) inserts clause (2A). Header gives assent April 19, 2010;
  section 1 provides immediate commencement except where otherwise stated.
- [27th Amendment Gazette](https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf),
  section 2, PDF page 2: inserts Federal Constitutional Court wording in clause
  (2A); PDF page 1 records assent November 13, 2025; section 1(2) is immediate.

The HTML display lacks punctuation included in the latest operation. Its 2010
text is not the current 2025 version. Prior wording is available in note #11;
that is publisher-preserved evidence needing primary cross-check, not a verified
original 1973 edition. P.O. amendment and constitutional revival dates differ.

## Article 8 and First Schedule — suitable; separate temporal entities essential

Four Article 8 text candidates: baseline, May 4, 1974 insertion; November 21,
1975 substitutions; 1985 global terminology change. The Article 8 wording itself
does not change merely because temporary First Schedule entries change.

Sources and exact operations:

- [Fundamental Rights](https://www.pakistani.org/pakistan/constitution/part2.ch1.html),
  Article 8, notes #17–20 preserve prior paragraph (3)(b) and clause (4) wording.
- [First Amendment](https://www.pakistani.org/pakistan/constitution/amendments/1amendment.html),
  section 3 adds qualifying words in (3)(b); section 17 changes the Schedule.
  Header distinguishes assent May 4 from Gazette publication May 8, 1974.
- [Fourth Amendment Gazette](https://www.na.gov.pk/uploads/documents/1491974219_713.pdf),
  section 2(a)–(b), PDF pages 1–2, substitutes (3)(b) and the Schedule scope
  in clause (4); assent November 21, publication November 25, 1975. The HTML
  act transcription omits section 2(b): reconstructing solely from it is unsafe.
- [First Schedule](https://www.pakistani.org/pakistan/constitution/schedules/schedule1.html),
  heading and notes #956–962. Its scope names Article 8(1) and (2), via (3)(b)
  and (4). Schedule parts, sub-parts, reused entry numbers, and qualifications
  must survive parsing. Do not infer general constitutionality from this link.
- [21st Amendment Gazette](https://www.na.gov.pk/uploads/documents/1420800195_264.pdf),
  sections 1 and 3, PDF pages 1–3: January 7, 2015 commencement; two-year
  sunset; temporary entries 6–9.
- [23rd Amendment Gazette](https://www.na.gov.pk/uploads/documents/1491460727_515.pdf),
  sections 1 and 3, PDF pages 1–3: assent March 30, 2017, publication April 3;
  deemed effect January 7, 2017; two-year sunset; different entries 6–7,
  including a specifically qualified Anti-Terrorism Act reference.

Three bounded Schedule events were reconstructed: 2015 insertion, expiry of the
21st provisions and retrospective 23rd insertion in 2017, and 2019 expiry.
These are not the whole Schedule history. Prior Schedule replacement HTML is
available, but its earlier entries and later changes were not fully reconciled.
A scoped exemption edge must preserve target clauses, qualifiers and validity.

## Article 90 — confirmed substantial 18th Amendment substitution

Four candidates: prior Article 90 preserved in note #227, P.O. 14/1985 replacement,
Eighth Amendment insertion/renumbering, and Eighteenth Amendment replacement.

- [Federal Government chapter](https://www.pakistani.org/pakistan/constitution/part3.ch3.html),
  Article 90 and notes #227–230. Note #227 spans Articles 90–96; only its
  Article 90 row is extracted. The first attempt detected three Article 90
  labels and stopped; current extraction excludes historical footnote labels.
- P.O. 14/1985, Schedule item 20, substitutes Articles 90–96. Order date is
  March 2, 1985; the March 10 revival notification must be tracked separately.
- [Eighth Amendment](https://www.pakistani.org/pakistan/constitution/amendments/8amendment.html),
  section 9 renumbers existing text as (1), inserts (2); chapter notes source
  November 9, 1985. Primary date confirmation remains for human review.
- Eighteenth Amendment, section 28, substitutes Article 90 as a whole. The
  chapter source supplies the text immediately before replacement. It is a
  good bounded 2010 comparison; the newest chapter retains a trailing quote
  that is an editorial artifact requiring review rather than silent correction.

## Article 175 — confirmed 21st changes; most expensive review sample

Nine text candidates: 1973 baseline; Fifth Amendment (1976); P.O. 14/1985;
18th (2010); 19th (2011); 21st (2015); 23rd deemed effect (2017); sunset (2019);
27th (2025). Sources:

- [Courts chapter](https://www.pakistani.org/pakistan/constitution/part7.ch1.html),
  Article 175, notes #430–438. Separate Article 175A and later lettered articles.
- [Fifth Amendment Gazette](https://www.na.gov.pk/uploads/documents/1493112906_562.pdf),
  section 4 changes clause (3)'s separation period from three to five.
  PDF page 1 gives assent September 13, 1976 and immediate commencement for
  this section. Schedule changes in section 18 also need this date.
- P.O. 14/1985, Schedule **item 33**, changes five to fourteen. The chapter's
  note #435 points to item 1; that locator is incorrect for this operation.
- Eighteenth Amendment, section 66, inserts Islamabad High Court and explanation.
  [Nineteenth Amendment](https://www.pakistani.org/pakistan/constitution/amendments/19amendment.html),
  section 3 substitutes that explanation; assent January 1, 2011 with immediate
  commencement despite the title's 2010 year.
- 21st Gazette section 2 inserts a temporary proviso/explanation in (3), linked
  to temporary Schedule entries 6–9. The scan was rendered and visually read.
- 23rd Gazette section 2 inserts a different proviso linked to entries 6–7;
  sections 1(2)–(3) distinguish assent, deemed effect, and sunset. Its preamble
  says the earlier provisions expired on January 6, 2017. In a day-based
  half-open representation the next-day boundary is January 7; this
  representation and retrospective treatment require human approval.
- Official 2025 consolidated edition, **printed page 91**, Article 175 and
  expiry footnotes, marks the 23rd proviso/explanation repealed upon expiry on
  January 6, 2019. Candidate exclusive end boundary is January 7, 2019.
- 27th Gazette section 19 inserts court names in (1); section 20 affects
  Article 175A, a separate provision. Current Article 175 candidates need
  punctuation cross-check against the primary text.

The website retains the 23rd proviso in the displayed Article 175 and Schedule,
uses March 30 rather than deemed-effect January 7 for insertion notes, and its
note #437 attributes a January 2019 omission to the 21st Amendment. These
conflicts are recorded, not inherited as legal truth. The official consolidation
also has editorial/date anomalies: Article 8's footnote prints 1985 against the
Fourth Amendment; its Gazette shows 1975. Even official consolidation footnotes
need checking against the amending instruments.

## Suspension, commencement and reconstruction limits

P.O. 14/1985 article 4 requires separately notified revival. The
[March 10 notification](https://www.pakistani.org/pakistan/constitution/orders/enforcement_of_constitution_order.html)
excludes Articles 6 and 8–28; the
[December notification](https://www.pakistani.org/pakistan/constitution/orders/enforcement_of_constitution_moj.html)
ties their revival to revocation of the proclamation. Raw links were acquired,
but no operational timeline across all suspensions or court-invalidated orders
was certified. These are distinct questions from reconstruction of amended text.
Missing 2007 proclamation bytes block any affected operational reconstruction.
Do not derive legal-force intervals from amendment dates or retrieval timestamps.

## Measured effort and checks

Acquisition began with the index at **09:31:47 UTC**. Source inspection,
Gazette discovery, visual checks and candidate generation ran through
**09:42:19 UTC** (10 minutes 32 seconds shared elapsed time, including network
waits). Work was interleaved across articles; manual per-article minutes were
**not separately measured** and are not estimated. Human-review time is unknown. Per-article automated timings below are from the
09:53:55–09:53:58 UTC rerun; they exclude acquisition, common hash validation,
source export and legal review.
The first successful combined reconstruction execution took **2.43 seconds**;
this measures code execution, not legal review or total feasibility effort.

| Article | Generated candidates | Automated reconstruction seconds | Work driving review cost |
| --- | ---: | ---: | --- |
| 6 | 4 | 0.057 | predecessor text, 1985 revival, 2025 punctuation |
| 8 + Schedule subset | 4 + 3 events | 0.121 | omitted act section, scoped entries, retrospective sunset |
| 90 | 4 | 0.170 | nested historical block, heading/quote artifacts, revival |
| 175 | 9 | 0.151 | missing Fifth change, wrong locator, scans, expiry conflicts |

Eight focused tests passed: raw bytes/provenance and preserved acquisitions,
failed acquisitions, bounded discovery, operation preconditions, corrupt
snapshot rejection, required-source stop, latest-acquisition selection by retrieval
time, and real-candidate provenance plus
selected separation-period/expiry checks. They establish experiment safeguards,
not semantic legal verification. Subsequent scoped ingestion and database
checks are recorded in [validation](../docs/validation.md). Retrieval, model
evaluation and benchmark results remain unimplemented.

## Coverage recommendation and review gate

Recommend current-text inventory with primary-source reconciliation, then a
small human-reviewed historical subset: Article 6 and 90 around 2010; Article
175 plus qualified First Schedule entries across 2015–2019. Article 8's text
and the Schedule must remain distinct timelines. Broader 1973–1985 coverage is
more costly because predecessor evidence and operational revival need review.
The owner approved this proposal with explicit changes: Article 175(1) also
covers the 2010, 2011 and 2025 changes; the proviso/Schedule chains form Tier B;
1973/1976/1985 predecessors and Article 8 remain unverified Tier C. The review
hash-pins existing wording and dates. See [ingestion coverage](../docs/ingestion.md).
Do not market complete current coverage or full 1973-to-present correctness.

Specs 001 and 002 are approved. Spec 001 implementation and scoped acceptance are complete;
primary structural reconciliation and exact reconstruction replay are recorded
in the acceptance report. Whole-current wording and operational history remain
unverified, and source defects are explicitly quarantined. No Spec 002 implementation or Spec 003 has started. Missing-source
reconstructions remain stopped. LLM provider/budget and publication remain open.
