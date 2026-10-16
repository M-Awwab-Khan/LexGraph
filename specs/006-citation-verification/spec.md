# Feature Specification: Citation-constrained generation and verifier

**Branch:** 006-citation-verification | **Created:** 2026-10-14
**Status:** Owner approved the available held-out judgments. All model judgments are now complete after two authorized retries; only supplemental review of those two new judgments remains before final acceptance.
**Input:** Owner: “yes go ahead with spec 6”; accepted Specs 001–005 and approved gold.

## User scenarios and testing

### Story 1 — Answer from dated reviewed evidence (P1)

Resolve a question's date through the accepted deterministic resolver, retrieve
bounded reviewed graph evidence, and generate atomic claims citing only supplied
version/relation IDs. Render answer prose from those claims in code, with the date
and coverage warnings. No free model-written summary can bypass claim checks.
Unknown coverage, ambiguous unsupported dates and provider failures yield an
explicit abstention/error. Reviewed absence is metadata, not constitutional text.

### Story 2 — Check and flag every claim (P1)

Resolve each cited ID independently against the accepted snapshot; verify
membership, review eligibility, exact supplied content and half-open date validity.
Relation assertions preserve direction/scope and require their source versions
for a claim to be eligible. Structural nodes and unverified amendment operations
cannot be cited. A separate provider-neutral support verifier sees only candidate
claims and their cited passages/date, never gold. Unsupported, uncertain, malformed
or failed checks are withheld from answer prose and retained in rejected_claims
with visible flags. Semantic support is an LLM assessment, not legal certification.

### Story 3 — Measure generation fairly (P1)

Use the same generation/verifier model/settings/prompts and 16-unit budget for
directed graph v2, routed flat and plain flat on the approved fresh panel. Keep
historical graph v1/flat comparison separate. Preserve all existing scores/code,
source hashes and graph stores. No tuning of frozen retrieval/gold. Development
calibration uses the seven original dev cases plus seven expanded dev cases
selected deterministically by type/ID hashes (three lookup, two multi-provision,
two explicit-reference), before model calls. Original systems: graph v1 and flat;
edition-point systems: graph v2, routed flat and plain flat. Human calibration is
required before new held-out generation; all outputs/failures remain in denominators.

## Functional requirements

- FR-001: Generic injected invoke boundary; reuse the configured Vertex/Gemini
  model and pinned SDK. No credentials in outputs. Sequential single attempts;
  no automatic reranking, regeneration or hidden provider retries.
- FR-002: Strict bounded JSON generation: abstained boolean and atomic claims
  {text, citations}. Reject extra fields/free prose, duplicate/empty citations,
  malformed claims and contradictory abstention. Generation receives no gold,
  distances, answers, judge decisions or unsupported source text.
- FR-003: A deterministic evidence projector resolves canonical IDs against the
  snapshot, validates supplied rows, and adds provenance, scope and absent-state
  metadata without inventing text. Model context must match verifier evidence.
- FR-004: Validate every citation/claim before semantic calls. Strict support JSON
  must decide every eligible claim exactly once with supported/uncertain booleans
  and rationale. Missing/extra decisions or uncertainty fail closed. Preserve raw
  generation and support responses, prompts, usage and sanitized errors locally.
- FR-005: Render only passed claims. Expose rejected claims/flags, coverage gaps,
  truncation, assumed date, provenance and verification status for Spec 007's UI.
  Partial answers say they are partial. A full verification rejection is abstention,
  not a provider error. Provider failures are errors and are scored as failures.
- FR-006: Independent evaluation judge reuses the accepted blinded rubric and sees
  actual passages. Report released answer metrics and separate pre-verifier candidate
  metrics, rejection rate, verifier failures/calls and generation usage. Never
  describe emitted-claim precision as full-answer faithfulness/completeness.
- FR-007: Freeze configuration/source hashes before dev generation. Store each
  attempt atomically, resumably and immutably; cache-only replay makes zero provider
  calls and retains original scores/outputs. Reports preserve pending judgments.
- FR-008: Calibration approval binds exact source/configuration and reviewed report
  hashes. Human review is never self-approved. New test answers require deterministic
  samples plus all boundaries, disputes, uncertainty and verifier rejection cases.
  Gold/corpus approvals already obtained remain valid and are not requested again.

## Measurable acceptance criteria

- SC-001: Offline adversarial fixtures block unknown, unsupplied, structural,
  expired, unreviewed, altered-source and unclosed-relation citations; every
  released claim has supplied, resolved, reviewed and date-valid citations.
- SC-002: Tests cover unsupported claims, verifier uncertainty/failure, malformed
  JSON, abstention, mixed partial claims, injection-like data, absence, date
  assumptions, context integrity, budgets and sequential cache replay.
- SC-003: Existing regressions and evaluation smoke pass; frozen retrieval hashes
  and all saved benchmark sources remain unchanged. CLI provides a dated answer
  and visible flags; unknown requests make no generation/support calls.
- SC-004: Immutable live dev outputs, separate support/judge audits and concrete
  calibration pack exist; owner review is required before held-out calls.
- SC-005: Following calibration approval, the fresh149 three-system and historical43
  two-system answer runs preserve failures and original gold. Report accuracy,
  semantic citation support/completeness, temporal correctness where applicable,
  evidence recall, abstention, verifier effects and review status. No superiority
  threshold, invented scores or automatic acceptance while human review is pending.
- SC-006: Cached replay matches outputs/scores with zero live calls. Public artifacts
  contain metadata/aggregates only; legal passages and raw responses stay ignored.

## Scope

No Spec 007 UI, API hosting, gamification, legal advice, new legal corpus, gold,
LEGAL-UQA scoring or publication. Edition-point coverage does not certify current
legal force. Spec 006 can be technically implemented while its human/model gates
remain explicitly pending; do not mark final acceptance or start Spec 007 then.
