# Deterministic graph queries — Spec 004

The API reads the accepted Postgres graph and answers structural and reviewed
amended-text queries using code alone. It makes no embedding, generation or
judge calls. This is the foundation for later graph retrieval, not a generated
answer system or a graph-versus-flat accuracy result.

## Use the JSON CLI

With the existing `lexgraph-pk-db` container running and the Spec 001 bundle
available locally:

```sh
python3 -m src.graph get_article article/6 --as-of 2010-04-19
python3 -m src.graph get_article article/175/clause/1 --as-of 2025-11-13
python3 -m src.graph amendment_history article/175/clause/3/proviso --as-of 2017-01-07
python3 -m src.graph cross_refs article/175 --as-of 2017-01-07
python3 -m src.graph exemptions article/8 --as-of 2017-01-07
python3 -m src.graph children article/175 --as-of 2017-01-07 --recursive
```

Use `--store bundle` for the checked local-bundle backend without Docker.
`--exact-node` excludes descendant history/cross-reference results; descendant
origin IDs are otherwise preserved. Children are immediate by default;
`--recursive --max-depth N` returns breadth-first descendants and flags truncation.
Numeric article IDs and lettered IDs such as `175B` are accepted aliases. Clause
and ScheduleEntry identities use their canonical paths. Invalid requests exit
nonzero with a JSON error. Valid missing IDs return `not_found`.

## Python interface

```python
from src.graph import GraphAPI, GraphSnapshot, PostgresGraphStore

accepted = GraphSnapshot.accepted()
store = PostgresGraphStore.snapshot(accepted)
api = GraphAPI(store)
result = api.get_article("article/175/clause/3/proviso", "2019-01-07")
assert result["status"] == "absent"
```

The five methods are `get_article`, `amendment_history`, `cross_refs`, `exemptions`
and `children`. All accept an `as_of` string (`YYYY-MM-DD`); omitted dates use UTC
today and set `assumed_date:true`. Outputs retain accepted bundle/snapshot hashes.
There is no HTTP listener in this spec. A service loads one coherent snapshot;
construct a new snapshot to refresh. The accepted bundle is required locally to
validate the database against the approved graph; deployments without that
artifact are outside this acceptance.

## Reading the results correctly

- `present`: an independently reviewed version covers the date.
- `absent`: a reviewed absent-state version covers the date; its stored text is
  empty and its evidence/provenance is retained.
- `unknown`: the graph has no reviewed version covering the date. It never
  substitutes unverified display/context wording or extrapolates a known version.
- `not_found`: the structural identity is not in the accepted graph.

Whole Article 175 and Article 8 wording remain unknown even where reviewed
clauses or qualified incoming relations exist. The API never assembles verified
clauses into a supposedly verified whole article. Coverage is half-open
`[covered_from, covered_until)`, and independent coverage windows appear in results.

`cross_refs` returns stored outgoing REFERS_TO; `exemptions` returns stored
incoming EXEMPTS, preserving qualifications, Article 8(1)/(2), via 8(3)(b), exact
relation IDs, sources and all controlling version IDs. The target Article 8 text
can remain unknown while a Schedule exemption assertion is reviewed. An empty
result refers only to stored reviewed source-node scope. Its `coverage_status`
reports coverage of those known sources, not completeness of the Constitution.

History returns complete stored reviewed chronology, including absent states,
coverage baselines, amendments and expiry. It distinguishes assent, publication,
deemed effect and sunset dates, and marks each version past/current/future relative
to the requested date. This is not a reconstruction of what was knowable at that
time and does not certify operational legal force. Operation IDs/targets/sections,
source locators and transcription hashes are returned; source amending passages
are not emitted as separately reviewed wording. Instrument review does not
silently approve a scanned transcription.

Children/hierarchy are a sourced, unversioned structural inventory. Every child
has its own reviewed text status at the requested date. Listing a structural node
is not evidence that it existed at that date. Canonical ordering preserves numeric
and lettered identities and repeated Schedule-entry paths.

## Validation and artifacts

85 ID/date expectations were frozen before implementation in
[query cases](../eval/graph/cases.json), using existing approved facts. A further
36 checks cover every reviewed relation at start, last covered day and exclusive
end, including exact qualifications and controlling evidence. Synthetic unit
fixtures use conspicuously nonlegal strings and poison markers to detect leakage.

```sh
python3 -m pytest tests/test_graph_queries.py -q
python3 scripts/report_graph_queries.py
LEXGRAPH_DB_TESTS=1 python3 -m pytest tests/test_postgres_graph.py -q
```

[Deterministic evaluation](../results/graph-query-eval.json) contains case outcomes,
response hashes, repeat/bundle parity and table fingerprints, without publishing
source passages. [Acceptance](graph-query-acceptance.json) records regression
checks. Hosted CI was updated; its local test selection is verified, but a hosted
run is not claimed. Original gold/split and baseline results remain unchanged.

Only the existing 25 reviewed A/B versions and 12 reviewed relations are legal
answer evidence. Tier U/C wording is excluded throughout. Broader historical
coverage, currentness certification and source publication remain open.
[Spec 005 graph retrieval](graph-retrieval.md) is now complete; Spec 006 remains unstarted.
