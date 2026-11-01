# Spec 003 flat-RAG baseline

The baseline uses the accepted reviewed corpus: 25 A/B provision versions,
including explicit absent states, and 12 approved qualified relation assertions.
Each assertion is a flat source-backed document. No graph traversal, automatic
amendment expansion or gold-answer-driven query rewriting is used. Broader
unverified wording is excluded. This is a bounded historical experiment, not
verified coverage of the entire Constitution or today's law.

## Corpus, index and retrieval

Chunk configuration: 1200 exact characters with 120 overlap; IDs hash text,
provenance, labels, date windows, parent spans and evidence-unit mapping. The
current reviewed documents fit into 37 chunks. Absent text is clearly marked
metadata; it is not reconstructed operative wording. Relation bodies retain
reviewed qualification scope. All source hashes are checked against raw snapshots.

Postgres schema `baseline` is separate from accepted `lexgraph` ingestion tables.
Vector snapshots pin corpus, embedding configuration, dimension, vector hashes
and ordered chunk IDs. The configured Vertex embedding model produces 3072
values per vector. Documents use RETRIEVAL_DOCUMENT and queries RETRIEVAL_QUERY,
following [Google's embedding task documentation](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/embeddings/get-text-embeddings).
The replaceable embedding protocol can use a different provider with a new index
identity. Cached vectors are reused only for exact matching configuration and
corpus hashes; prior snapshots are preserved.

Flat retrieval applies reviewed half-open date windows before exact pgvector
cosine ranking. Ties use chunk ID; default top-k/evidence budget is 16. For this
small corpus, the active-date subset often fits entirely within that budget.
Consequently this baseline can receive all approved evidence for some dates;
results cannot establish a broad retrieval advantage for a future graph system.
Independent reference ranking matches Postgres on five probe dates, including
2010 changes, 2017/2019 boundaries and no reviewed 2026 evidence.

## Models and output auditing

Vertex service-account credentials stay in ignored private local files. Model
settings are reused with owner authorization; unlimited spending is recorded.
A project-local venv uses the supported unified LangChain Google integration.
System packages are unchanged. Generation/judging use temperature 0, JSON output,
60-second SDK timeout, no automatic LangChain retries and an 8192 output-token
ceiling. Provider model aliases and response-resolved model metadata are logged;
provider nondeterminism is possible even at temperature 0.

Flat generation receives only date/question and retrieved passages, with exact
chunk IDs and source metadata. Missing date coverage yields deterministic
abstention without a generation call. The output schema includes claim text and
chunk citations. Invalid/fabricated/unsupplied/wrong-date/missing citations retain
explicit flags rather than being silently rewritten. Malformed responses preserve
raw output and count as failed attempts. Production post-hoc semantic verification
and application flows remain later specs; this is an evaluation adapter.

The closed-book adapter receives only question/date and the same generation
model/settings. It has no retrieval/citations and is research-only. Citation and
retrieval metrics remain N/A as required by Spec 002.

Judge prompt `LexGraphPK-judge-v2` receives blinded answers, gold, dated evidence
and actual supplied passage text. Citation support must use the cited passages;
full gold alone cannot support an unrelated citation. Raw judge JSON, prompt,
uncertainty/disputes, token usage and invalid-decision errors are saved alongside
all outputs. Missing/invalid judges remain pending, and provider failures are not
dropped from denominators. Monetary charges remain unknown/null because no
billing export or pinned unit-price calculation was supplied. Known generation,
judge and embedding usage is logged separately; zero cost is not assumed.

## Commands

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-models.txt -r requirements-eval.txt
.venv/bin/python scripts/probe_vertex.py
.venv/bin/python scripts/build_flat_index.py
.venv/bin/python -m pytest tests/test_baseline.py tests/test_evaluation.py -q
.venv/bin/python scripts/run_flat_evaluation.py --split dev --system both
```

Connectivity probes make authorized live calls. Corpus/vector caches are in
ignored `data/processed/baseline/`; exact provenance/size and five retrieval parity
checks are recorded in `docs/flat-index-manifest.json`. Real output, judge and
human-review packs stay in ignored immutable `results/runs/baseline-*` folders.
Credential values are never printed. Install from the resolved baseline lock file
for exact reproduction; it records all venv distribution versions.

## Human calibration and held-out gate

The approved 50 original questions and their existing hashes/splits stay unchanged.
Executable originals: 7 dev and 43 test; all 619 LEGAL-UQA rows remain quarantined.
Dev questions contain Article 6/90 text and required-abstention cases, but no
multi-hop/Schedule examples. Synthetic fixtures exercise the missing citation/
exemption support mechanics without claiming real judge calibration for that
stratum. Report this calibration gap rather than tuning on held-out cases.

Each live dev run produces `human-review.md` with answers, gold, judgments, claims
and retrieved text. Human approval is required for judge calibration, separately
from previous gold approval. A `calibration-template.json` pins model/index/
prompt/split configuration and the dev batch; its reviewer/time fields begin null.
The held-out command rejects execution until `docs/reviews/baseline-calibration-owner.json`
contains actual human review for that configuration. No agent self-approval.

After calibration, run `--split test --system both`. Each real report specifies a
human sample of at least 10% (minimum 10, capped at size), plus all boundary cases
and disputed judgments. Store review records with ID, run hash, original decision,
reviewer/time, correction and rationale. Preserve original model/judge outputs.
No held-out score may guide changes to retrieval, prompts, questions or gold.
Results remain provisional until the required review is recorded. A graph-quality
comparison must wait until later graph adapters exist.


## Recorded development calibration

Both seven-item dev runs completed without generation failures. The owner reviewed
and approved both concrete model/judge packs; approval, configuration hash and
run hashes are in docs/reviews/baseline-calibration-owner.json. The approved review
explicitly flags an incorrect closed-book refusal which the judge had labeled
temporally correct. Deterministic scoring counts this refusal as a failure.
Cases requiring abstention have no gold retrieval units and do not inflate the
all-gold recall denominator. Prior raw dev reports are preserved; these scoring
corrections apply to the subsequent held-out runs. Dev scores are calibration
data, not held-out performance claims.


## First held-out results and acceptance

43 questions per system. Owner reviewed 23 required cases per system, including
all selected boundary/dispute cases and the two malformed judges. The two approved
schema corrections retain accuracy 0, leaving original model outputs untouched.
Effective human-review status and scores live in the tracked summary; immutable
raw reports retain their initial human_review_completed:false status and link to
the external approval ledger for final interpretation.

| Metric | Flat-RAG | Closed-book control |
|---|---:|---:|
| Accuracy | 58/86 = 67.4% | 10/86 = 11.6% |
| Temporal correctness | 29/43 = 67.4% | 5/43 = 11.6% |
| Gold-claim citation completeness | 19/42 = 45.2% | N/A |
| Retrieval recall of gold units | 61/71 = 85.9% | N/A |
| Failed provider attempts | 8/43 (HTTP 429) | 1/43 (HTTP 504) |

Cited-claim support precision is 100% under the reviewed judge decisions, but
this excludes citation-free refusals and failed requests; it must not be presented
as complete coverage. Completeness uses the frozen compound-gold/all-required-unit
mapping and may penalize fragmented claims/citations even when answer accuracy is
correct. The control's questions ask about reviewed evidence scope; these results
must not be generalized to model legal knowledge. Actual token usage is recorded;
unknown failure usage and monetary charges remain null, not zero.

No failed item was retried, removed or replaced. Unlimited spending does not lift
Vertex request/capacity limits. Future comparisons should explicitly account for
provider availability. After the first runs, a generic coverage guard was added
so uncovered dates need no remote embedding; usage snapshot sharing was corrected,
and provider truncation was disabled explicitly. These are later reliability
changes, not a revised held-out score. First-run implementation remains pinned at
d58dbdc; no held-out rerun or test-driven prompt/ranking adjustment was made.
See docs/flat-baseline-acceptance.json and results/flat-baseline-heldout.json.
Spec 004 has not started.

## Sequential failure-retry follow-up (2026-10-11)

At the owner's request, retry only the original eight flat-RAG failures and one
control failure, with concurrency one and a 15-second pause between questions.
All original flat failures occurred during query embedding; the control failure
occurred during generation. No embedding HTTP 429 occurred in this follow-up.
Seven of eight flat retries returned answers; original/010 reached generation
but returned HTTP 504. The control original/014 returned an answer graded zero.
Flat original/009's first judge call failed; a separate judge-only follow-up
succeeded on its saved answer, with both audits preserved. The owner reviewed
and approved all nine retry cases and the follow-up judgment.

| Combined follow-up metric | Flat-RAG | Closed-book control |
|---|---:|---:|
| Accuracy | 70/86 = 81.4% | 10/86 = 11.6% |
| Remaining generation/request failures | 1/43 | 0/43 |

[Retry summary](../results/flat-baseline-sequential-retry.json) and
[owner review ledger](reviews/baseline-sequential-retry-owner.json) pin the
individual retry reports and review pack. These conditional follow-up results
combine the original successful outputs with one new answer attempt per failed
request. The local uncovered-date guard is active, so original/020 abstained
without an embedding/generation call. Original accepted first-run results above
remain unchanged; no prompts, gold answers, split or ranking were tuned. The
absence of embedding 429 is consistent with a transient quota/capacity issue,
but does not establish the exact provider cause or guarantee future availability.
