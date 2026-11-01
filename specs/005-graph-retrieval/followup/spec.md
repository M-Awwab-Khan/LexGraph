# Spec 005 follow-up: directed retrieval and vector fallback

Created 2026-10-14. Owner authorized this follow-up before Spec 006.
Status: complete, with the preserved numeric-validation limitation documented in
docs/directed-fresh-results.md. Spec 006 remains unstarted. Preserve frozen v1 and
expanded results.

## Scenarios

1. Resolve explicit Article/Clause mentions using deterministic query syntax and
   only dated, reviewed graph versions. Article descendants remain independently
   reviewed fragments; do not certify an unreviewed parent. Unknown explicit
   targets produce visible coverage gaps, never invented text or unrelated answers.
2. Give requested provision evidence first, follow incident reviewed REFERS_TO /
   EXEMPTS links when the query requests references/exemptions, and preserve atomic
   source closure. Fill remaining capacity from vector ranking for disconnected or
   unnamed provisions. No model-based routing or inferred legal relations.
3. Compare equal unique-evidence budgets 4/8/16 with frozen graph v1, plain flat and
   a flat control using identical explicit-target routing (no graph relations).
   Reference documents count as evidence and consume the same budget. Diagnostics
   separate routing effects, linked-source closure and graph benefit.

## Acceptance and integrity

- Pure deterministic retrieval; no unreviewed, out-of-date or unknown IDs emitted.
- Explicit syntax supports Article 10, Article 10A, Article 10(1), Article 10
  clause 1, canonical IDs and an explicit proviso. Mixed known/unknown requests
  retain gaps; independently reviewed descendants never certify a whole Article.
- Unique budgets, atomic relation support, deterministic order/reasons, and finite
  index/date/input bounds are tested. No gold labels/IDs influence retrieval.
- Only the approved expanded 41 dev questions may choose candidate settings.
  Do not rerun or tune on the inspected 168 test questions. Freeze implementation
  and dev-selected configuration before exposing fresh question content/results.
- Prepare a separate source-backed corpus/gold pack from previously unused article
  families (judiciary/elections/emergency/civil-service/military/general). Same
  pinned primary edition point; new text/date/link/gold require owner review.
- Fresh confirmation includes named, unnamed phrase lookup, references and broad
  multi-provision cases plus unsupported coverage. Report template/cluster
  dependence; superiority is not an acceptance requirement. No fresh model calls,
  loading or scoring before approval. Spec 006 remains unstarted.
