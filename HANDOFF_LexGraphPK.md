# HANDOFF: LexGraph-PK

**Audience:** coding agent (Codex) taking over implementation.
**Owner:** Awwab (personal project; NOT the team FYP).
**Method:** spec-driven development. Specs and evals come before implementation.
**Status at handoff:** nothing is built. Ideation, positioning, scope, and build order are decided. Your first job is scaffolding plus the data feasibility spike (see section 9).

---

## 1. One-paragraph summary

LexGraph-PK is a question-answering system for the **Constitution of Pakistan (1973)** that models the text as a **temporal knowledge graph** (Parts, Chapters, Articles, Clauses, Amendment acts, Schedule entries) so that questions can be answered **as of a specific date**. Generation is **citation-constrained**: the model may only cite graph nodes it was given, and a verifier checks every citation before an answer is returned. The system is evaluated quantitatively against flat RAG and no-retrieval baselines using the public LEGAL-UQA benchmark plus an original multi-hop/temporal question set. A gamified learning layer (quizzes, amendment-tracing, leaderboards) is **generated from the graph**, not hand-authored.

## 2. Origin and context

- A 4th-semester prototype existed: a flat RAG chatbot for Pakistani law with Duolingo-style gamified learning (multiple age groups) and leaderboards. This project is the scaled-up successor.
- Reason for a graph: legal text is hierarchical and cross-referential (constitution, article, clause, amendment, schedule).
- The core novelty claim is **point-in-time correctness and citation-verifiability, measured**, not "GraphRAG on a new corpus".

## 3. Positioning and prior art (do not overclaim)

| Item | What it is | Implication |
|---|---|---|
| de Martim, "An Ontology-Driven Graph RAG for Legal Norms: A Structural, Temporal, and Deterministic Approach" (2025, arXiv:2505.00039) | Temporal graph RAG for a constitution, demonstrated on Brazil | Closest academic prior art. Our delta: Pakistan, amendment-driven versioning, citation verification, quantitative benchmark eval, open artifacts. |
| LegalGraphRAG (ACL 2026, arXiv:2605.28120) | Multi-agent graph RAG (Researcher / Auditor / Adjudicator) for case-law reasoning | Inspiration for a scoped retrieve, verify, synthesize pipeline. Do not replicate its full complexity. |
| LEGAL-UQA (arXiv:2410.13013) | 619 Urdu-English QA pairs from Pakistan's constitution, each with article context | Public benchmark. Mostly single-article lookup, so it is insufficient to show graph value. |
| Dahl et al., "Large Legal Fictions" (arXiv:2401.01301) | Legal hallucination rates for LLMs | Motivation for citation verification. |
| Pakistan Law Bot (pakistanlawbot.com) | Live commercial platform: AI chat, judgments, drafting, lawyer marketplace. Claims "version-track every amendment" and "every citation is real" | Direct competitor on marketing claims. No public architecture, evals, or open artifacts. |

**Defensible position:** narrower and deeper (one document, the Constitution) with a reproducible, benchmarked methodology and open artifacts (graph plus eval set). Do not claim "first to do temporal or citation-checked legal QA in Pakistan". The claim is "measured and open".

*Reference IDs above came from web search in the planning conversation. Verify each exists and matches before citing in any README or paper.*

## 4. Goals

1. Temporal knowledge graph of the Constitution (hierarchy, amendment-versioned articles, schedule exemptions as edges).
2. Hybrid retrieval: vector similarity as entry point, graph traversal for structural and temporal context.
3. Citation-constrained generation plus post-hoc citation verification.
4. Evaluation harness: LEGAL-UQA plus an original multi-hop/temporal set, against flat-RAG and no-retrieval baselines. Metrics: answer accuracy, citation-faithfulness, temporal correctness.
5. Graph-derived gamification: quizzes, amendment-tracing, leaderboards.
6. Web app: cited Q&A and an amendment timeline per article.
7. Publish the graph and the eval set as reusable artifacts.

## 5. Non-goals (explicitly out of scope)

- Case law and judicial precedent. Reserve an extensible node type only; do not populate it.
- Statutes other than the Constitution (Penal Code, provincial acts, etc.).
- General constitutionality or conflict reasoning. Model only exemptions explicitly stated in the Schedules (for example the First Schedule's exemption relative to Article 8).
- Urdu generation and voice. English official text only (Urdu is future work).
- Legal advice. Present strictly as an informational and educational tool, with a disclaimer in the UI.
- Multi-tenancy or enterprise auth. A single evaluation instance is enough.

## 6. Project constitution (principles every spec must satisfy)

Put this in `/constitution.md` at repo root and treat it as binding.

1. **Evidence-only answers.** The model never answers a legal question without retrieved graph evidence. If evidence is missing, say so.
2. **Citation integrity.** Every citation in an answer must resolve to a graph node ID that was supplied to the model *and* is valid at the query's `as_of` date. Unverifiable claims are flagged, never silently kept.
3. **Temporal by default.** Every query resolves against an `as_of` date (default: today). Nothing queries "the article" without a date.
4. **Provenance on all text.** Every stored article/clause version records its source (URL or amendment act) and a `verified` flag. Reconstructed historical text is `verified: false` until a human confirms it.
5. **No invented law.** The agent must never fabricate, paraphrase-into-existence, or "fill in" constitutional text, amendment wording, or dates. If a source is missing, stop and ask the owner.
6. **Every feature ships with an eval.** Acceptance criteria must include a measurable check, not only "it works".
7. **Deterministic core.** Graph queries (`get_article`, history, cross-refs) are pure code with unit tests and no LLM calls.
8. **Reproducibility.** Ingestion is a re-runnable pipeline from raw sources to graph; raw sources are snapshotted and hashed.

## 7. Domain model (graph schema, draft; finalize in Spec 001 after the spike)

**Nodes**
- `Part`, `Chapter`, `Article`, `Clause` (clause nests under article; sub-clauses allowed)
- `ArticleVersion` / `ClauseVersion`: the text of a provision valid in a time window (`valid_from`, `valid_until` nullable), with `source`, `verified`
- `Amendment`: act number (e.g., 18th), enactment date, effective date, title
- `ScheduleEntry`: item in a Schedule (e.g., First Schedule laws exempted from Article 8)
- `CaseLaw`: reserved stub type, unpopulated

**Edges**
- `CONTAINS` (Part → Chapter → Article → Clause)
- `HAS_VERSION` (Article/Clause → Version)
- `AMENDS` (Amendment → Article/Clause), carrying the operation (substitute, insert, omit) and the amending text
- `SUPERSEDES` (Version → previous Version)
- `REFERS_TO` (provision → provision cross-reference)
- `EXEMPTS` (ScheduleEntry → Article), meaning exempt from review under that article

**Invariants to test:** for any article and any date, at most one valid version; version windows do not overlap; every Version except the earliest has a `SUPERSEDES` link; every `AMENDS` edge has a dated Amendment.

## 8. Technology choices (defaults, owner may override)

- **Language:** Python for ingestion, retrieval, eval; TypeScript/React (Next.js) for the web app. Owner's stack is Python, TypeScript, React, Next.js.
- **Storage:** the graph is small (roughly 280 articles, ~27 amendments). Postgres with pgvector and recursive CTEs, or SQLite plus NetworkX, is sufficient. Neo4j is acceptable if the owner wants it, but is not technically required. **Ask the owner once before choosing; default to Postgres + pgvector.**
- **LLM access:** abstract behind one interface so the provider is swappable. Do not hardcode a provider or commit keys.
- **Embeddings:** a single replaceable embedding module.
- **Testing:** pytest for backend, Vitest for frontend. CI runs unit tests and the eval smoke subset.
- **Spec tooling:** GitHub Spec Kit flow (constitution, specify, plan, tasks, implement), or plain markdown in `/specs/NNN-name/{spec.md,plan.md,tasks.md}`. Plain markdown is the default if Spec Kit is not installed.

## 9. Build order and specs

Write the constitution and Specs 001-003 first. **Write later specs only after learning from earlier ones**; specs for retrieval/generation written before seeing the real graph will be wrong.

### Step 0: Data feasibility spike (do this BEFORE Spec 001)

Goal: learn how hard historical-version reconstruction really is.

- Source of current text: https://www.pakistani.org/pakistan/constitution (snapshot; snapshot and hash it).
- Pick 3-4 articles with dramatic amendment histories (suggested: Article 6, Article 8 with the First Schedule exemption, an article substantially rewritten by the 18th Amendment, one touched by the 21st Amendment).
- Reconstruct each article's version history from the amendment acts. Amendment acts use amending language ("for the words X substitute Y"), so reconstruction is semi-manual: LLM-assisted extraction, human-verified.
- Deliverable: `/spikes/history-reconstruction.md` with per-article findings, source URLs, time spent, failure modes, and a recommendation on coverage scope.
- **If an amendment source cannot be found, stop and report; never guess.**
- Expected scope outcome: full coverage of the current text, plus fully versioned history for a chosen subset of parts. Do not claim more coverage than is verified.

### Spec 001: Graph schema and ingestion
Finalize section 7 using spike findings. Pipeline: raw snapshot, parse (Part/Chapter/Article/Clause), amendment application, graph load. Acceptance: invariants in section 7 pass; spot-check of hand-verified articles matches.

### Spec 002: Evaluation set and harness (before any RAG code)
- Obtain LEGAL-UQA (619 QA pairs) and normalize into the harness format.
- Author **40-60 original questions** (owner reviews and signs off on gold answers): multi-hop (e.g., an exemption in a Schedule plus the article it modifies), temporal ("what did Article X say before the Nth Amendment", "was Y in effect in year Z"), and Schedule-exemption questions. Each has a gold answer, gold citation node IDs, and an `as_of` date.
- Metrics: answer accuracy (LLM-judge with rubric, plus human spot-check), citation-faithfulness (all citations resolve and support the claim), temporal correctness (right version for the asked date), retrieval recall of gold nodes.
- Systems compared: (a) no-retrieval LLM, (b) flat RAG, (c) LexGraph-PK.
- Gold answers requiring legal judgment must be flagged for the owner, not decided by the agent.

### Spec 003: Flat-RAG baseline
Chunk, embed, retrieve, answer with citations to chunk IDs. This is the number to beat. Run the Spec 002 harness against it and record results in `/results/`.

### Spec 004: Graph store and deterministic query API
`get_article(id, as_of)`, `amendment_history(id)`, `cross_refs(id)`, `exemptions(article_id)`, `children(id)`. No LLM. Unit tests against hand-verified facts. Most correctness lives here.

### Spec 005: Retrieval
Vector search for entry nodes, graph expansion (parents, children, cross-refs, relevant amendments, exemptions), and `as_of` extraction from the natural-language query (phrases like "before the 18th Amendment", "in 2015", "currently"). Ambiguous dates default to today and the answer states the assumed date.

### Spec 006: Citation-constrained generation and verifier
The model receives only retrieved nodes with IDs and may cite only those IDs. A verifier resolves every citation, checks validity at `as_of`, and checks claim support. Failures are flagged in the UI, not hidden. Report citation-faithfulness on the eval set.

### Spec 007: Web app
Cited Q&A, an amendment timeline per article (visual version history), an "as of" date picker, and the not-legal-advice disclaimer.

### Spec 008: Graph-derived gamification
Quiz generation from graph structure (which amendment changed X, fill-in-the-clause, trace the amendment chain), age-tiered difficulty, leaderboards. Questions must be generated programmatically from the graph and carry citations to node IDs.

## 10. Proposed repo layout

```
/constitution.md
/HANDOFF.md                 (this file)
/specs/NNN-name/{spec.md,plan.md,tasks.md}
/spikes/
/data/raw/                  (snapshots, hashed, never edited)
/data/processed/
/src/ingest/ /src/graph/ /src/retrieval/ /src/generation/ /src/verify/
/src/api/ /web/
/eval/{questions/,harness/}
/results/
/tests/
/docs/                      (positioning, related work)
```

## 11. Working agreements for the agent

- Work one spec at a time. Do not start spec N+1 before spec N's acceptance criteria and evals pass.
- Open the conversation with the owner for any decision listed in section 12 instead of choosing silently.
- Never fabricate legal text, amendment content, dates, citations, or benchmark numbers. Mark unknowns as unknown.
- Record every judgment call in `/docs/decisions.md` (short ADRs).
- Keep eval results honest: if the graph does not beat flat RAG on temporal questions, report that and flag it to the owner rather than tuning the question set.
- Commit small, with tests. No secrets in the repo.

## 12. Open decisions for the owner

1. Storage: Postgres + pgvector (default) vs. Neo4j.
2. LLM provider and budget for generation and for LLM-judge evaluation.
3. How much amendment history to version in v1 (decided after the spike).
4. Spec tooling: Spec Kit vs. plain markdown specs.
5. Whether to eventually publish the graph and eval set (and optionally write a short paper); affects licensing and documentation effort. Check licensing of the source text before redistributing the dataset.
6. Competitor comparison: the owner plans to test Pakistan Law Bot's live chat with temporal queries such as "What did Article 6 say before the Eighteenth Amendment?" and "Which laws are exempted from Article 8 review under the First Schedule?". Results, if collected, belong in `/docs/competitor-notes.md` and the eval writeup.

## 13. First actions (in order)

1. Create the repo skeleton from section 10 and commit `constitution.md` (section 6).
2. Snapshot and hash the pakistani.org constitution text into `/data/raw/`.
3. Run the section 9 Step 0 spike and write up findings.
4. Draft Spec 001 from the spike findings and Spec 002 (eval) for owner review.
5. Stop and report to the owner before starting Spec 003.
