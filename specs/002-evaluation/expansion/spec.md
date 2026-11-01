# Spec 002 addendum: Expanded corpus and held-out evaluation

**Created:** 2026-10-13
**Status:** Complete. Owner approved new wording/dates/mappings/gold on 2026-10-14;
isolated live/replay comparisons completed with no query failures. Spec 006 unstarted.

## Objective and integrity

The owner requested a larger held-out set before Spec 006 and selected expansion
of the reviewed corpus and new test families. Legacy 50 cases, seven dev/43 test,
graph/index and results remain unchanged. Increase independently reviewed source
content, not just wording variants; graph superiority is a hypothesis, not an
acceptance requirement. Current flat16 saturation (at most 14 active units) is
recorded as the reason question-count growth alone cannot address the comparison.

## Scope

Prepare a new source-backed edition-point corpus from the already snapshotted
National Assembly consolidation, covering additional rights, parliamentary,
executive, legislative-competence, intergovernmental and public-finance/audit
families. Proposed reviewed point is 2025-11-21 with exclusive cutoff 2025-11-22,
matching the frozen primary edition. This is demonstration text coverage, not
legal commencement or a certificate of operational force. No older history is
silently promoted. Proposed legal units/relations start unverified and need owner
review before embedding, loading or scoring.

Target at least 60 legal units across 25 new articles, 120 new held-out questions
and a separate development cohort, grouped by article family. Single lookup,
qualified local references, longer/disconnected multi-provision tasks and unknown
coverage must all be represented. Date/name paraphrases of the same evidence
signature are dependent variants, not independent observations; report family
counts and macro scores. Primary-source extraction and exact gold quotes remain
locally reviewable, with source hashes and page/section locators.

## Fair comparison

Freeze corpus, candidate questions, family split and identical retrieval settings
before results. Equal unique-evidence budgets 4, 8, 16 are predefined sensitivity
checks; 16 is primary. Do not selectively limit the flat corpus, add distractors
solely to hurt it, give graph gold IDs, remove hard cases or tune after held-out
inspection. Measure recall and all-required coverage by family; assess answer
accuracy/faithfulness later in Spec 006. Keep existing default graph configuration
as a frozen reference; larger-index support must be reviewed and tested separately.

## Acceptance

1. Candidate corpus has at least 60 sourced units/25 articles with exact raw
   provenance and explicit review flags; source parsing failures stop affected units.
2. At least 120 new held-out candidates plus grouped dev cases; no duplicate
   question or evidence-signature cross-split leakage. Legacy hashes unchanged.
3. Concrete owner review packs cover proposed texts, date coverage, links and gold.
   No agent-approved gold/text and no scored run before the two owner gates.
4. Both systems use the same approved corpus/query vectors/dates and budgets;
   measured superiority is not required. Failures and losses remain in reports.
5. Parser/review/split guards pass offline; acceptance distinguishes preparation,
   pending legal review and actual measured results. Spec 006 remains unstarted.
