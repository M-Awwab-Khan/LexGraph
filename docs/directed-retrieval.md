# Directed retrieval follow-up

The owner authorized a Spec 005 follow-up before generation. Preserve v1 and the
inspected expanded held-out panel; select settings on its 41 approved dev cases
only. The owner approved the fresh packs; final confirmation and zero-call replay
are complete. See [fresh measured results](directed-fresh-results.md).

The new pure retriever routes explicit Article/Clause targets to reviewed dated
versions, prioritizes reviewed links when references/exemptions are requested,
and fills remaining capacity using vector ranking for disconnected provisions.
This replaces broad hierarchy-neighbor expansion in the new version only.
Unsupported explicit targets retain coverage gaps; wholly unsupported wording
requests return no unrelated evidence. Reviewed descendants remain fragments;
they never certify an unreviewed whole Article. Bare parent mentions accompanying
specific clauses are recorded as scoped context, not separate whole-text targets.

References preserve source qualifiers and legal direction. Graph relations have
atomic source closure; the budget counts every unique relation and support unit.
The routed-flat control uses the same explicit routing and skips graph traversal,
retaining baseline relation-document behavior. This separates name lookup from
graph-specific gains. The date/provider/index interfaces remain replaceable.

## Development evidence and use

Development-only zero-call calibration compared reference-first and vector-first
candidates at budgets 4/8/16. The predefined primary selection rule uses dev
family-macro all-required recall, then macro recall, then reference-first tie break.
Selected: reference first, three vector entry seeds, two reference hops, 64 visited
nodes. At16 the selected hybrid and routed-flat control both cover 71/71 required
units and 41/41 full cases; v1 covers 64/71 and 34/41, plain flat69/71 and39/41.
This is dev evidence, not a fresh held-out result or a graph superiority claim.

Library: `src.retrieval_v2.DirectedRetriever`, with injected reviewed graph,
index store and embedding interface. CLI over an existing approved corpus:

```sh
.venv/bin/python -m src.retrieval_v2 'Quote Article 10(1) and Article 90' --corpus legacy --as-of 2010-04-19
.venv/bin/python -m src.retrieval_v2 'Quote Article 999' --as-of 2025-11-21 --cache-only
```

Unknown dates/unsupported targets skip providers. A cache-only missing vector
returns a sanitized error; it never enables live calls. CLI/index checking does
not promote or write source texts. Existing corpus coverage is bounded, including
the one-day expanded edition point; default-today can legitimately return unknown.

Fresh confirmation will use previously unused article families from the same
pinned primary edition, including named and unnamed phrase requests, literal
references, disconnected multi-provision tasks and unsupported coverage. Freeze
the implementation before authoring these questions, separately review new
text/date/mappings/gold, then compare all controls on the same enlarged corpus.
Exact-quote and phrase tasks remain limited retrieval tests; no answer accuracy,
new historical certification or Spec 006 work follows.

The owner approved 100 fresh excerpts across 90 unused families, 25 reference
assertions (including one flagged local mapping), the proposed edition point and
149 fresh gold questions. Signed candidates are immutable; the joint projection
retains actual approval origin per unit. Combined corpus: 220 excerpts and 39
assertions. Database: `lexgraph_pk_directed_v2`; both older databases are read-only
for this experiment. The 134 saved older document vectors are reused unchanged.

After the combined index is built, its separate local adapter is available:

```sh
.venv/bin/python -m src.retrieval_v2.combined_cli 'Quote Article 999' --as-of 2025-11-21 --cache-only
```

The adapter injects the approved joint snapshot/index into the frozen retriever;
it does not alter retrieval rules or confirmation code. Runtime defaults to UTC
today, outside this edition point; provide a supported date when querying that
scope. Source-derived bodies remain locally ignored pending publication review.

Validation: 152 regression tests passed before fresh calls. Production CLI checks
returned no unrelated evidence for an unknown target and returned the required
evidence for the numeric-order case using only the saved vector. Both older
databases and the fresh index were unchanged during queries. Every frozen source
hash still matches. Primary frozen recall is 225/235 (95.7%) directed, 223/235
(94.9%) routed flat, 213/235 (90.6%) plain flat and 190/235 (80.9%) graph v1.
The source-only reference stratum is 15/15 versus 11/15 routed and 9/15 plain,
over four cases; unnamed strata still have misses. No universal superiority or
answer accuracy claim follows. One strict order-check failure is preserved in
all first scores; a separate post-run numeric audit proves selected sets/metrics
agree without altering retrieval code or the first report. Spec 006 unstarted.
