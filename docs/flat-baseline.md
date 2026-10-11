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
