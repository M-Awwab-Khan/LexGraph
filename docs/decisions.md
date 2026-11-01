# Decisions

## ADR 001 — Spec Kit setup (2026-10-10)

The owner installed Specify CLI 1.1.3 and requested that work resume.
Initialized its bundled templates offline with the generic integration and shell
scripts, storing commands in `.specify/commands/`. In the prior session, the workspace's `.codex`,
`.agents`, and `.git` directories were read-only placeholders. Generic integration
avoids writing into them. Codex slash-command registration is not installed.
The command instructions remain available as repository files.

## ADR 002 — Storage (2026-10-10)

The owner selected Postgres + pgvector in this conversation. Spec 001 must use
that choice once the spike establishes its schema and ingestion requirements.
No database has been provisioned yet.

## ADR 003 — Source acquisition gate (2026-10-10; superseded by ADR 006)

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


## ADR 006 — Acquisition restored and primary-source reconciliation (2026-10-10)

HTTPS acquisition succeeded and Git metadata is now writable. Initialized Git
and created the requested scaffold commit. Supersedes ADR 003's DNS blocker.
Acquired the linked HTML inventory plus primary National Assembly Gazette PDFs.
Original byte/hash checks pass. One 2007 proclamation link returns 404; affected
reconstructions stop and no content is invented.

Choose primary amending instruments to resolve publisher conflicts, but retain
both assertions and require human approval. The 23rd Gazette distinguishes
assent from retrospective effect and sunset; the displayed Article 175 retains
expired text. Fifth Amendment and Fourth Amendment Gazette checks exposed
missing/wrong footnotes and incomplete HTML operations. Even the official
consolidation contains a Fourth Amendment footnote year inconsistent with its
Gazette. None of these judgments makes candidate wording human verified.

## ADR 007 — Bounded textual spike and draft scope (2026-10-10)

Generate review candidates for Articles 6, 8, 90 and 175, and only the temporary
First Schedule entry subset. Store `text_change_date`, not certified legal-force
intervals: amendment date and revival are distinct. Do not infer continuous
operability through suspension/emergency or extrapolate unknown history.
The handoff's explicit first actions authorize drafts of Specs 001 and 002 from
these findings; this does not waive implementation acceptance ordering. Stop
before Spec 003. Historical coverage recommendation awaits the owner's decision.

## ADR 008 — Research control and benchmark edition (2026-10-10)

The handoff requires an offline no-retrieval model comparator. Keep it isolated
from product QA, which always requires retrieved evidence. No-retrieval citation
and retrieval metrics are N/A where unavailable, not perfect scores. Benchmark
context dates cannot default silently to today: LEGAL-UQA predates later changes;
unknown edition alignment must be reviewed/quarantined before temporal scoring.
No provider/budget selected and no paid model runs authorized by these drafts.

## ADR 009 — Publication and review artifacts (2026-10-10)

Keep raw and derived source HTML/text local and ignored; commit code, source
metadata, findings and spec drafts. The acquired rights page reserves HTML
formatting/presentation rights and attributes historical note wording to its
1986 editor. Publication of HTML, notes or derived datasets remains a separate
owner/licensing decision; no legal conclusion about redistribution is asserted.

## ADR 010 — Owner-approved tiers and immutable review (2026-10-10)

Record the owner's exact wording/scope approval and pin original candidate text,
dates and evidence hashes. Derive verified Tier A/B slices only; keep all original
whole-article predecessor candidates and the Article 8 chain Tier C, unverified
and excluded from eval. The Tier C instruction limits the general wording
approval. Approval cannot authorize later edits with different bytes.

## ADR 011 — Bounded amended-text coverage (2026-10-10)

Use explicit coverage windows, not operational legal-force certification. For
Article 6/90 retain only Apr 18 and Apr 19, 2010 as boundary demo days; these
coverage limits are not additional legal commencement dates. Article 175(1)
starts Apr 19, 2010, changes Jan 1, 2011 and Nov 13, 2025, and ends exclusively
Nov 22, 2025 (the Nov 21 source edition). Keep proviso and Schedule timelines
independent. Expiry boundaries are exclusive Jan 7, 2017/2019. Nothing certifies
present-day 2026 text or the abeyance/revival period.

## ADR 012 — Local Postgres and source ambiguity quarantine (2026-10-10)

Use the cached pgvector pg17 image in an isolated Docker container with a named
volume and no published ports. Run migrations/load through container-local psql.
Do not silently repair duplicate clause labels in Articles 63, 260 and 274:
retain whole display text unverified, stop clause extraction and log discrepancies.
Structural IDs and source hashes are deterministic; two fresh imports and repeat
imports are compared independently from database run timestamps.

## ADR 013 — Primary inventory supersedes discovery assumptions (2026-10-11)

The frozen HTML scan's 308 identifiers omitted four multi-letter displayed IDs.
Independent primary-PDF contents reconciliation finds 329 identifiers: 312 HTML
entries and 17 inactive entries absent from HTML, including 203CC and 270AAA.
Keep the original inventory unchanged as acquisition evidence. Add only sourced
primary status displays for missing inactive entries; stop if an active primary
entry is absent. The count measures identities including omissions, not active
articles. Reconciliation certifies structural coverage, not all current wording.

## ADR 014 — Context identities and quarantine satisfy structural scope (2026-10-11)

Separate Article 63's proviso after (l) and Article 260's quoted definitions using
explicit structural context IDs; do not pretend these are new numbered clauses.
Normalize superscript/bracket annotation around labels, while retaining source
body brackets. Article 274 repeats (2) in HTML although the primary printed page
182 labels (3); quarantine HTML clause extraction rather than silently correcting
it. Fourth Schedule part II repeats entry 13 after label normalization: quarantine
that entry identity while preserving the whole display. These do not block A/B
history, and remain outside evaluation as unverified displays.

## ADR 015 — Immutable dataset revisions and explicit change events (2026-10-11)

Load parser revision 001.2 into `lexgraph_pk_v2`, with independent reproduction
`lexgraph_pk_v2_repro`; preserve earlier databases. Stable logical identities
remain the same while parser metadata can be compared across immutable datasets.
Every reviewed version has a dated amendment/expiry event or an explicit earliest
coverage baseline. Baseline dates are demonstration limits, not commencement.
Postgres checks event dates against effective/sunset instrument dates. Broad
unknown/proposal/order context never creates dated AMENDS. No extra historical
wording is promoted by this revision; existing owner approval suffices.


## ADR 016 — Dataset edition and license uncertainty (2026-10-11)

Pin HF revision and author repository commit. Import every HF row and preserve
bilingual fields; reconcile 621 author CSV rows to 619 distinct question texts
without combining differing duplicate answers. Exact context correspondence is
not a reviewed legal date: the linked PDF cutoff is 2018-05-31 while the paper
bibliography calls it 2023. Quarantine all 619 until reviewed row-level alignment.
Repository MIT is recorded separately from absent HF license metadata; publication
remains undecided.

## ADR 017 — Gold approval and connected-family held-out split (2026-10-11)

Owner reviewed the concrete pack and replied “yes i saw, and i approve it”. Pin
all 50 case hashes and accepted graph bundle in a separate approval ledger; keep
approved candidate bytes unchanged. Four cases test required abstention. Freeze
whole-provision groups before model runs and hold out the connected temporary
proviso/Schedule family. This yields 7 dev and 43 test originals; no multi-hop or
Schedule dev examples remain. Record calibration limitations instead of leaking
boundary variants into dev or changing splits after results.

## ADR 018 — Generic Google model access and owner spending choice (2026-10-11)

Owner requested a generic interface such as LangChain/LangGraph, plans to supply
Gemini/Vertex credentials, and explicitly set an unlimited cap. Implement an
injected invoke interface and lazy Google factory; do not couple harness metrics
to a provider. Credentials stay external and explicit generation/judge model
names remain unset. No live model calls were made. Unknown usage/cost stays null;
unlimited budget does not mean unlogged spending.


## ADR 019 — Reuse owner-authorized Vertex credentials (2026-10-11)

Owner authorized using the AI credentials already configured in medi-connect's
web environment, while displaying variable names only. Copy the service-account
JSON into LexGraph's ignored .credentials directory and map Vertex project/region
to GOOGLE_CLOUD_PROJECT/GOOGLE_CLOUD_LOCATION in ignored .env. Local credential
and environment files use mode 0600; the credential directory uses 0700. Reuse
the source chat model for generation/judging and preserve its embedding model
setting. The optional Google factory loads .env without overriding process
settings. Credential equality and mappings were checked without displaying
values; the source environment is unchanged. No live provider call was made.


## ADR 020 — Bounded flat corpus and separate vector schema (2026-10-11)

Use the same approved evidence universe for baseline and later graph comparisons:
25 provision versions plus 12 qualified relation assertions, all as flat documents.
Exclude unreviewed broad current displays. Relation assertions are data, not graph
traversal. Absent states are explicit metadata. Fixed 1200/120 character chunking
currently yields 37 chunks. Apply date filtering for all systems; differences
should measure retrieval/generation rather than giving a baseline expired text.
Exact cosine ranking uses a separate baseline Postgres schema and top-k 16.
The small active corpus often fits that budget; record this comparison limit.

## ADR 021 — Judge uses actual cited passages (2026-10-11)

Spec 002's first judge prompt supplied gold evidence but lacked actual retrieved
passages. Introduce judge-v2 before any live development/held-out judgments so
semantic citation support uses the supplied cited text. Preserve raw judgments,
prompts, invalid responses and usage; do not infer support merely from node-ID
resolution or full gold wording. Original gold and split hashes remain unchanged.

## ADR 022 — Model-backed dev review precedes held-out execution (2026-10-11)

The owner authorized Spec 003 and existing credentials/unlimited budget. Minimal
chat and document/query embedding probes succeeded. Development runs are allowed
under that authorization; human judge calibration is a separate required gate
before held-out execution. Pin model/index/prompt/split configuration in the
calibration ledger. Do not treat gold approval as approval of model outputs or
self-approve the required human sample. Financial charges stay unknown rather
than substituting zero for missing billing data.


## ADR 023 — Preserve first held-out failures and reviewed score revisions (2026-10-11)

The first held-out runs attempted 43 items per system. Flat-RAG recorded eight
HTTP 429 failures; control recorded one HTTP 504 failure. No failed item was
retried or dropped. Two malformed judge schemas left scores pending. The owner
reviewed 23 required items per system and explicitly approved schema-only fixes
for flat original/029 and control original/042; both accuracy scores remain zero.
The ledger and effective summary preserve original raw judgments separately.
Flat accuracy is 58/86 and control 10/86, including provider failures. Citation
precision on cited claims is not completeness: strict gold-claim completeness
is 19/42 for flat-RAG. No graph performance claim follows from these numbers.

## ADR 024 — Post-run reliability fixes do not rewrite held-out performance (2026-10-11)

Uncovered dates previously requested a remote query embedding before returning
an empty result; this produced an avoidable rate-limit failure on a required
abstention. Check local reviewed date coverage first, so unknown dates abstain
without any model/embedding call. This is a generic coverage/failure safeguard,
not question-specific retrieval tuning. First held-out artifacts remain unchanged;
no held-out rerun or replacement score is reported. Also snapshot embedding usage
lists rather than sharing mutable counters, and explicitly disable provider
embedding truncation as declared in the configuration. First run implementation
is pinned at d58dbdc; subsequent fixes are distinguished in acceptance metadata.

## ADR 025 — Owner-requested sequential retry follow-up (2026-10-11)

The owner requested retrying the nine failed requests sequentially. The eight
flat-RAG failures occurred at query embedding before context/generation; the
control failure occurred during generation. Use concurrency one and a 15-second
pause between questions. Original first-run reports and approved scores remain
unchanged. Seven flat retries and the control retry returned answers; one flat
generation returned HTTP 504. No embedding HTTP 429 recurred. One retry judge
call failed; a separate sequential judge-only attempt on the saved answer
succeeded. Preserve all attempts and distinguish the generic local coverage
guard already implemented after the first run. The owner reviewed and approved
all nine retry cases including the follow-up judgment. Combined follow-up
accuracy is 70/86 (81.4%) flat-RAG and 10/86 (11.6%) control. This is an approved
conditional retry experiment, not a replacement of the first-run benchmark.

## ADR 026 — Deterministic library and CLI over the accepted graph (2026-10-12)

The owner authorized Spec 004. Freeze 85 ID/date query expectations before code
(commit 7926883); reuse the accepted database schema and existing container.
Read actual physical columns in one repeatable-read/read-only snapshot, validate
redundant provenance/link rows and compare the snapshot hash to the accepted
bundle. Expose a pure query library and JSON CLI without adding HTTP/framework
or model dependencies before later retrieval/web requirements. Preserve both
existing graph and baseline tables. Refresh by constructing a new snapshot.

## ADR 027 — Bounded graph queries do not broaden legal certification (2026-10-12)

Independently reviewed clauses do not certify whole Article 175; Article 8 wording
remains unknown despite reviewed incoming exemptions. Cross-reference/history
queries include descendants by default but retain actual origin IDs and offer
exact-node mode. Children expose unversioned structure, not historical existence.
Empty edge results describe only the stored reviewed sources, not full legal
absence. History is complete stored amended-text chronology with future/past/date
annotations, not as-known-at-time reconstruction or operational legal force.
Source operations expose IDs/targets/locators/hashes; their raw transcriptions,
including scanned passages, are not promoted to reviewed wording. No new gold,
source acquisition, verification scope or model-backed performance claim follows.

## ADR 028 — Reuse frozen vectors and measure graph expansion separately (2026-10-13)

The owner authorized Spec 005. Freeze defaults and 25 date/four closure expectations
in cadd30c, then implementation in 60eda8e before live outputs. Reuse the 37-unit
accepted index, excluding relation documents from provision entry ranking. Select
three seeds, traverse up to two hops/64 nodes, and atomically close relation
support within 16 unique units. Parent/child and reverse relation traversal are
navigation, not new legal assertions. Preserve canonical direction/qualification,
absence and independent clause coverage. Amendment/structure metadata is noncitation
context. Query embeddings use one HTTP attempt, sequential pacing and a checksum
cache; no generation/judge calls or database writes occur.

## ADR 029 — Ambiguous years are not guessed legal dates (2026-10-13)

Full ISO/calendar dates and explicit as_of resolve directly. Before/after uses
sourced amended-text effect; assent requires explicit wording. Retrospective
23rd effect remains distinct from assent/knowledge-at-time. Year/range/conflicting
phrases default to UTC today with warnings and candidate range under the handoff.
Unsourced amendment or unsupported relative date returns needs_clarification
without a model call. No natural-language model/date hallucination is introduced.

## ADR 030 — Preserve retrieval deficits rather than tune held-out cases (2026-10-13)

All 50 original cases attempted, 47 actual query embeddings and three local date
coverage skips; zero failures. Held-out gold-unit recall: graph 69/71, flat16 71/71,
seed-only 57/71. Graph does not beat full flat retrieval; at most 14 active units
fit the flat budget. Expansion diagnostic is not equal-final-budget superiority.
Graph misses the absent proviso in original/025 and 2025 clause 1 in original/031;
no depth/ranking/gold tuning follows. Global no-evidence handling catches three of
four gold abstention cases; original/019 can retrieve unrelated evidence despite
requested unverified wording. Future generation must test semantic support and
abstain, not equate nonempty retrieval with answerability. Preserve every original
baseline/gold/split and label these scores as retrieval-only, not answer accuracy.

## ADR 031 — Expand source coverage before generation (2026-10-13)

The owner selected expansion of reviewed corpus and new test families before
Spec 006. Prepare a separate versioned edition-point panel: 120 unverified
excerpts across 80 articles, 14 proposed references and 168 held-out/41 dev
questions, grouped into disjoint article families. Source date comes from the
pinned primary PDF preface (21 November 2025), not acquisition time; point coverage
does not establish commencement or operational force. Stop extraction for
ambiguous Articles 59/89. Five local-reference gold cases need explicit review.
Require new hash-bound corpus and gold approval before loading/embedding/scoring.
Compare equal unique-evidence budgets 4/8/16 (primary16), preserve legacy results
and graph defaults, and report template/family dependence and any losses. Larger
question counts and larger corpus do not constitute a graph superiority claim.

## ADR 032 — Approve and isolate the expanded retrieval panel (2026-10-14)

The owner replied "yes aproved" to the concrete corpus/gold review request,
including the proposed edition-point dates, 14 reference mappings and five flagged
local-reference cases. Record exact pack/corpus/gold hashes in the new owner
ledger; preserve the signed candidate artifacts unchanged and create a separate
reviewed projection. The frozen legacy index caps ranking at 100 chunks, so add
a versioned exact-ranking adapter supporting this 134-unit corpus. Keep the
three-seed/two-hop/64-node expansion code unchanged. Store the new index in
lexgraph_pk_expanded_v1 and use a validated projected graph snapshot; never replace
the accepted legacy graph/database/index. Freeze implementation in bcd0ac0 before
expanded model calls. Sequential document/query calls have one HTTP attempt and
checksum caches; all query failures remain in every system's denominator.
Docker Desktop was inactive on resume and was restarted with only the project
container before acquisition of any expanded vectors.

## ADR 033 — Preserve budget trade-offs and traversal misses (2026-10-14)

Expanded retrieval attempted 209 cases (168 test/41 dev) with zero query failures.
Primary held-out graph16 recall is 257/286 (89.9%), flat16 278/286 (97.2%);
all-required coverage is 131/158 versus 150/158. Graph leads at smaller predefined
budgets: graph4 86.7% versus flat4 47.6%; graph8 88.1% versus flat8 72.7%.
At 16 reference recall is 42/42 versus 41/42, lookup 93/94 for both, and broad
multi-provision recall 122/150 versus 144/150. All 29 graph gold-unit misses were
outside the visited two-hop neighborhood; neither budget nor node cap caused
them. Do not describe this as overall superiority or generated-answer accuracy.
Preserve 1 win/22 losses/135 ties at primary budget, family macro scores and the
unchanged original historical panel. Cached replay matches the live logical hash
with zero model calls and unchanged database fingerprints. A document read
timeout was explicitly resumed; a strict unused-tail numeric check was corrected
after 31 dev cases and before any held-out scoring, with no retrieval change.
No held-out-driven traversal/ranking tuning or Spec 006 work is included.

## ADR 034 — Directed retrieval and dev-only selection (2026-10-14)

The owner authorized a small Spec 005 follow-up before generation. Add v2 source
modules; keep every frozen legacy source/result unchanged. Resolve explicit dated
targets to independent reviewed versions, retain unknown/partial coverage, follow
reviewed links when requested, and fill disconnected context from vector ranking.
Compare a routed-flat control with identical parsing to isolate routing effects.
Dev-only calibration uses 41 approved cases, zero provider calls and zero held-out
queries. Choose reference-first by the predefined dev macro metrics/tie break.
At 16 both v2 and routed-flat cover 71/71 units and 41/41 cases. Freeze in 48d8978
before fresh question authoring; do not label direct lookup as graph superiority.

## ADR 035 — Fresh approval and preserved numeric-validation limitation (2026-10-14)

Author 100 unverified source units from 90 previously unused article families,
25 reference mappings and 149 fresh questions after the retrieval freeze. Stop
ambiguous Article 185. The owner explicitly approved both packs, point dates and
all mappings including one flagged local resolution. Record exact hashes and
actual approval origin per unit in a separate joint projection; store its 259-unit
index in lexgraph_pk_directed_v2, reusing 134 document vectors and embedding 125 new
ones. Freeze the confirmation runner in c21d5a9 before calls. All 144 covered query
requests succeed; five out-of-point cases use no provider. The frozen harness
rejects one near-tied rank-order comparison (fresh/048) and counts it as a failure
for every system. Keep that first report and its matching zero-call replay.
Separately audit unchanged native/reference retrieval on the saved vector:
selected evidence sets and all deterministic metrics match across 12 system/budget
outputs. The production CLI returns its gold evidence successfully. This is a
post-run validation diagnosis, not a new blind benchmark or ranking change.
Primary first-run recall: v2 225/235, routed-flat 223/235, plain-flat 213/235,
v1 190/235. Four source-only reference cases show 15/15 versus 11/15 routed and 9/15
plain. Report this small graph-specific sample and residual unnamed-query losses;
do not claim answer accuracy. Both older stores, source freezes and gold/results
are preserved. All 152 regression checks pass; no Spec 006 work is included.

## ADR 036 — Claim-only generation, fail-closed verification and fair controls (2026-10-14)

Owner authorized Spec 006. Keep frozen retrieval, gold and prior benchmark outputs
unchanged. Generate atomic claims with canonical evidence IDs and render prose
in code so an uncited free summary cannot bypass verification. Check ID membership,
review/date/content integrity and relation source closure deterministically, then
assess support with a separate gold-free model call. Withhold unsupported/uncertain
claims while retaining their text and flags for UI/review. A separate blinded gold
judge measures released and candidate answers; report precision and completeness
separately. Same-model generation/support/judging has correlated-error limitations.
Compare directed/routed/plain flat with identical generation/verifier/budget and
corpus; historical graph/flat is a separate panel. Calibration selection before
calls: all seven original dev plus deterministic type-stratified seven expanded
cases (3 lookup, 2 multi-provision, 2 reference). New held-out answer calls wait
for owner review of these actual calibration outputs. No new legal/gold approval
or Spec 007 work is needed for implementation.

## ADR 037 — Distinguish support validation from legal benchmark scores (2026-10-14)

The first development calibration outputs did not require semantic rejections.
Add a separate live synthetic verifier probe: an exact supplied synthetic quotation
and an unrelated literal phrase, both using explicitly synthetic fixture evidence.
This is additional development validation selected after those outputs, never
new legal gold or a blind performance score. Preserve its actual decisions and
attach them to the concrete owner calibration pack. Do not change frozen prompts,
retrieval or real gold. An independent zero-call replay also re-executes successful
pipelines from caches; unreproducible network failures must be explicitly preserved,
not described as re-executed successes.

## ADR 038 — Preserve verifier/judge disagreement and conditional acceptance (2026-10-14)

The frozen 35-output dev run has zero pipeline failures. Historical graph/flat
and expanded directed/routed flat score 14/14 accuracy points; expanded plain flat
12/14. In routed-flat expanded/137, the support verifier rejects one claim the
independent gold judge regards as supported. Citation completeness decreases
15/15 to 14/15 while accuracy stays 14/14. Preserve both judgments and highlight
possible false-positive withholding for actual owner calibration, not an automatic
faithfulness improvement. No prompts/gold/retrieval were changed after dev calls.
Independent cached pipeline replay matches all 35 records/five reports with zero
calls. Synthetic probe passes separately. Record implementation validation and
pending human/held-out gates; do not claim final Spec 006 acceptance or start 007.

## ADR 039 — Keep provider faults and response-usage limits explicit (2026-10-14)

The first completed historical answer panels contain provider timeouts and rate
limits, including missing gold-judge decisions. Preserve them in the first-run
reports; pending judgments remain null, not invented zero/correct grades. Any
follow-up provider attempts must be a separate conditional view. Review preparation
corrects the reused development-only pack heading for held-out records without
changing questions, outputs, prompts or scores, and indexes verifier/gold-judge
disagreements. Audit token usage as known response metadata: failed RPC usage is
unknown, and cached responses can repeat across logical outputs. Raw zero-token
initialization placeholders do not measure failed-call usage or monetary cost.

## ADR 040 — Replay the recorded runtime clock (2026-10-15)

Resuming after midnight exposed a replay mismatch in original/020: the explicit legal query date stayed fixed, but a current-date hint recorded yesterday differed from the replay clock. The standalone replay now injects the original recorded current anchor (or recorded assumed date) through the existing retriever today parameter. No original output, score, query date, frozen implementation or prompt is changed. Judge RPC failures remain preserved and explicitly unreplayed; successful generation/support can still be checked independently. Four targeted replay/review tests passed in 0.13s, including a cross-day explicit-date regression.

## ADR 041 — Complete failed judges in a separate conditional view (2026-10-15)

All 533 held-out first attempts are immutable: 33 pipeline failures and 23 missing released-answer judgments remain in the primary report. There are 26 distinct failed released/candidate judge requests. Allow one sequential follow-up per failed request, using the exact frozen judge and saved answers. Never regenerate answers, recheck claim support, retry pipeline failures or replace successful judgments. Publish derived scores separately as conditional judge completion, preserving all primary denominators/failures and requiring human review of new decisions. The first-pass five report hashes independently replay exactly: 477 full pipelines plus 23 generation/support-only outputs; 33 network failures explicitly unreplayed. Same-model correlation, time-varying provider reliability and unknown billed usage remain limitations.

## ADR 042 — Label shared-success results as exploratory (2026-10-15)

Provider reliability differed materially: fresh directed 15 pipeline failures, routed flat two, plain flat one. Even after the single judge follow-up, two directed judgments remain unavailable. Preserve all full-denominator rows and pending values. Add a post-hoc paired availability diagnostic using only cases where every compared system completed and has a released-answer judgment: 130 fresh and 29 historical cases. Selection never uses accuracy or support scores. Label the diagnostic conditional/exploratory, retain excluded IDs, and do not claim statistical superiority, an independent benchmark, or improved primary scores. All 533 generated answers are unchanged; a zero-call audit recomputes each conditional score/report.

## ADR 043 — Bind available-judgment approval and isolate the final retries (2026-10-16)

Owner response "yes i approve proceed" approves the previously presented available judgments and authorizes the proposed two sequential judge retries. Bind that approval to the exact reviewed pack and five report hashes, explicitly excluding unseen future judgments. Preserve every earlier report and answer. A separately named v2 follow-up made two successful requests, grading fresh/042 at 2/2 and fresh/139 at 1/2. New review scope is these two judgments only; all prior approvals persist. Do not infer approval of unseen judgments or start Spec 007 before Spec 006 acceptance.

## ADR 044 — Local web presentation over the accepted core (2026-10-16)

After final Spec 006 owner approval, implement Spec 007 with Next/React TypeScript and a standard-library loopback Python HTTP adapter. This avoids changing frozen Python SDK packages. Source browsing loads local reviewed snapshots without database/model access; answer runtimes initialize lazily and serialize requests. A runtime Next proxy keeps provider configuration off the browser. The interface exposes exact evidence, half-open date coverage, withheld claims, reviewed absence and unknown coverage; it never assembles article fragments or extrapolates the edition into current legal force. Public deployment, publication, gold expansion and gamification remain out of scope. CI browser checks use an explicit synthetic Python fixture; real local graph reads and an unknown-provision abstention were verified without provider calls.
