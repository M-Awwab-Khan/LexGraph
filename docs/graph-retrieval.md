# Date-aware graph retrieval — Spec 005

Retrieval resolves a date, selects reviewed provision entry nodes by vector
similarity, and expands the accepted graph. It returns evidence and provenance;
answer generation and semantic claim verification are Spec 006 work.

## Use the JSON CLI

```sh
.venv/bin/python -m src.retrieval 'What did Article 90 say before the 18th Amendment?'
.venv/bin/python -m src.retrieval 'Which exemptions apply?' --as-of 2017-01-07
.venv/bin/python -m src.retrieval 'What applies currently?'
```

The default uses existing Postgres/pgvector and the authorized Vertex query
embedding model. `--store bundle` uses the frozen local vectors/reference ranking;
it still needs a query embedding unless the vector is already cached. The normal
CLI initializes configured credentials even for a cache hit; `--cache-only` in
the evaluator supports replay with the provider disabled. Unknown
global date coverage or unsupported date phrases return without initializing
credentials or making an embedding call. Query vectors are checksum-protected in
ignored `data/processed/retrieval/query-vectors/` and reused by identical requests.

Defaults were frozen before measurements: three provision seeds, two traversal
hops, 16 unique evidence units and 64 visited nodes. CLI options are `--entry-k`,
`--max-hops`, `--evidence-budget`, and `--node-limit`; changing them is a different
configuration, not a replacement of the measured report.

## Python interface

```python
from src.retrieval import GraphRetriever, RetrievalConfig

retriever = GraphRetriever(snapshot, vector_store, query_embedder,
                           config=RetrievalConfig())
result = retriever.retrieve("Which exemptions apply?", as_of="2017-01-07")
```

`snapshot` is the validated Spec 004 store; `vector_store` implements the existing
index/search contract; the replaceable query embedder supplies `config` and
`query(text)`. The retrieval input contains only question/date. Gold answers and
required evidence IDs appear solely in the separate evaluator.

## Date resolution

Explicit `as_of` takes precedence and conflicting question hints generate warnings.
Supported language includes ISO dates, English full calendar dates, current/today,
and before/after sourced numbered amendments. Known ordinal words are supported.
"Before" means the day immediately before the reviewed text-effect boundary;
"after" starts at that boundary. Assent/enactment is used only when explicitly
requested. For the 23rd Amendment, text effect and assent remain separate.

Year-only/range/conflicting anchors have no unique day, so the handoff's ambiguity
rule defaults to UTC today with `assumed_date:true`, warning and candidate range.
Unsupported relative dates or an amendment without a sourced date return
`needs_clarification`, with no provider call or guessed historical evidence.
This is a bounded parser, not comprehensive natural-language interpretation.

## Expansion and citation scope

The unchanged 37-unit vector snapshot ranks chunks by cosine distance and ID tie
break; relation documents are excluded as entry seeds. Selected provision versions
lead to bounded parent/child traversal and incident REFERS_TO/EXEMPTS navigation
in either direction. Legal relation direction and qualifiers remain unchanged.
Every selected legal unit is reviewed and valid at the resolved date.

Relations fit the budget atomically with their supporting Schedule-entry and
controlling proviso versions. Failed packages are omitted with explicit truncation.
Legal evidence exposes canonical version/relation IDs, sources, date windows,
review IDs, absence states and traversal reasons. Structural inventory and relevant
change-event/instrument/operation metadata are marked `citation_eligible:false`.
Unverified U/C wording and raw unreviewed amending transcriptions are not supplied.

`ok` means retrieval produced some dated reviewed evidence. It does not establish
that the question is answerable from that evidence. Whole Article 175 or Article 8
wording can remain unknown while related independently reviewed evidence exists.
Absent-state versions describe reviewed absence; they contain no operative wording.
Future generation must abstain from unsupported claims, including when the retrieved
passages are unrelated to the provision requested.

## Measured retrieval results

Implementation `60eda8e` and configuration were frozen before live results.
All 50 approved originals were attempted: seven dev, 43 held-out. Query embeddings
ran sequentially with a three-second pause and one HTTP attempt per call. There
were 47 live embedding attempts, three local coverage skips, and zero failures.
Generation and judge calls were zero; billed cost and embedding tokens are unknown.
The identical vectors were used for the graph, flat16 and seed-only comparisons.

| Held-out metric | Graph16 | Flat16 | Three provision seeds only |
|---|---:|---:|---:|
| Required evidence-unit recall | 69/71 = 97.2% | 71/71 = 100% | 57/71 = 80.3% |
| Questions with all required units retrieved | 40/42 = 95.2% | 42/42 = 100% | 31/42 = 73.8% |
| Date-valid retrieved units | 395/395 | 426/426 | 122/122 |
| Provider failures | 0/43 | 0/43 | 0/43 |

These are retrieval-unit metrics, separate from the earlier answer accuracies.
One held-out no-evidence question has no required-unit denominator and is reported
separately. Four gold abstention cases exist across dev/test; the local no-evidence
check catches three. Dev original/019 retrieves unrelated reviewed evidence at a
date with active corpus coverage, although its requested wording is unverified.
This is a known generation/semantic-coverage requirement, not a correct-answer claim.

Graph expansion improves the seed-only diagnostic but does not beat flat16.
The active corpus has at most 14 units, so flat budget 16 can return everything.
Seed-only uses fewer final units and is a mechanism diagnostic, not a fair claim
of superiority over equal-budget flat retrieval. The two incomplete graph cases
are original/025 (missing reviewed absent proviso) and original/031 (missing the
reviewed 2025 clause 1 version); both are multi-hop. Temporal and Schedule strata
have full required-unit recall, matching flat16. Ranking/depth/gold were not tuned
from these held-out misses. Broader coverage or revised retrieval configurations
require distinct experiments; no performance benefit is claimed here.

## Reproducibility and checks

[Live report](../results/graph-retrieval.json) records split/stratum denominators,
case IDs/evidence IDs, configs, source hashes, usage uncertainty and table fingerprints.
[Cached replay](../results/retrieval-replay.json) reproduces the same logical hash
with zero model calls. All 47 successful query rankings/expansions match reference
results; all 14 graph/baseline table fingerprints remain unchanged.

```sh
python3 -m pytest tests/test_retrieval.py -q
LEXGRAPH_DB_TESTS=1 python3 -m pytest tests/test_postgres_retrieval.py -q
.venv/bin/python scripts/run_retrieval_evaluation.py --cache-only
```

[Acceptance](retrieval-acceptance.json) records 25 frozen date cases, four approved
seed closures, 152 offline regressions, 14 DB checks and the 116-test source-independent
CI selection. Hosted CI execution is not claimed. Source passages/query-vector files
remain ignored; original gold/split, graph, baseline reports and credentials are unchanged.
Spec 006 has not started.
