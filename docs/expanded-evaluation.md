# Expanded evaluation before Spec 006

Status: owner approved both packs, including dates and flagged reference mappings,
on 14 October 2026. The isolated expanded retrieval experiment and zero-call
replay are complete; generation and judging remain outside this panel. See
[measured results](expanded-retrieval-results.md).

The previous corpus has at most 14 active evidence units, so flat retrieval can
return all of them within its budget of 16. The owner chose new source content and
test families rather than more questions over the same small corpus.

The proposed corpus contains 120 complete excerpts across 80 articles and 14
literal-reference mappings. It uses the pinned National Assembly consolidation;
its preface on PDF page 5 is dated 21 November 2025. Proposed coverage is that
edition point only: [2025-11-21, 2025-11-22). It does not establish commencement,
earlier versions or operational legal force. Signed candidate files are preserved
unmodified; the isolated projection promotes only their approved text and links.
Articles 59 and 89 were excluded because repeated clause labels were ambiguous.

There are 209 proposed questions: 168 held-out across 64 article families and
41 development questions across 16 disjoint families. The set includes 120 lookup,
17 reference, 62 multi-provision and 10 unsupported-date questions. Five reference
questions (expanded/133–137) require confirmation of local clause mappings.

These are template-based retrieval tasks with quoted gold. Answer quality will
be measured separately. The ten unsupported-date cases share one coverage policy;
question counts are not independent legal-fact counts. Report family macro scores
as well as raw recall, all-required coverage, reference closure and provider
failures. The older historical benchmark remains a separate panel.

Both systems will use the same approved corpus, query vectors, dates and unique
evidence budgets of 4, 8 and 16; 16 is primary. Preserve the existing graph defaults
and report losses. Larger-index support must use a separate versioned experiment
because the frozen Spec 005 entry index is capped at 100 chunks. No held-out tuning
or promised graph advantage follows from this expansion.

## Review and reproduction

Run `python3 scripts/prepare_expanded_evaluation.py` with the existing raw sources
and `pdftotext` installed. It writes these local, ignored review artifacts:

- `data/processed/evaluation/expanded/corpus-owner-review.md`: excerpts, proposed
  dates, source pages, text hashes, 14 reference mappings and extraction limitations.
- `data/processed/evaluation/expanded/gold-owner-review.md`: all questions, quoted
  answers, evidence IDs, splits and the five flagged mapping cases.

The tracked `eval/expanded/review-index.json` binds corpus/gold/splits/review packs
by SHA-256 without publishing source-derived text. Candidate extraction preserves
printed brackets and hyphens and removes measured publisher margin/footnote fonts;
the owner must check wording against the PDF. Source bytes are never changed.
Corpus approval alone does not approve new gold. The approval guard rejects
missing, partial or hash-mismatched approval. A template is not an approval record.

Validation: 24 preparation/evaluation tests passed, including source-layout
guards, exact gold/provenance checks, family separation and pending-review refusal.
The broader evaluation/baseline/graph/retrieval regression passed 128 tests.
Re-extraction reproduced identical corpus, gold, split and review-pack hashes;
the original smoke logical hash and frozen Spec 005 implementation hashes match.
Legacy graph, gold, split, retrieval implementation and results are preserved.
The expanded experiment adds tests for larger-index ranking, the reviewed
projection, numeric parity, equal budgets and failure-aware family metrics;
132 regression tests pass. Approval is hash-bound in
`docs/reviews/expanded-owner-2026-10-14.json` and
the pre-run code freeze is `docs/expanded-implementation.json`. The separate
database is `lexgraph_pk_expanded_v1`; graph expansion uses a validated snapshot
of the approved projection and index rows are stored in its Postgres database.
Live run: `.venv/bin/python scripts/run_expanded_retrieval.py`; zero-call replay:
`.venv/bin/python scripts/run_expanded_retrieval.py --cache-only`.
Both runs attempted all 209 questions, including 168 held-out, with zero query
failures. The logical hashes match and replay made zero model calls; database
fingerprints are unchanged. Budget16 graph misses 29 gold units across 27 held-out
cases, all outside the visited two-hop neighborhood; no misses came from evidence
budget or node limit. A preparation timeout and a pre-held-out development
validation correction are separately preserved in their audit files.
Spec 006 remains unstarted.
