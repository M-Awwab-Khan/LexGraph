# Spec 007 — Dated constitutional research web app

Status: accepted for local research use, 2026-10-16; specified before implementation. Spec 006 accepted after both owner judgment approvals.

Provide a local Next.js/React TypeScript interface for cited Q&A and deterministic article history. Reuse accepted generation, verification and graph code unchanged. English informational/educational use only; visible not-legal-advice disclaimer. No public hosting, publication, new gold, corpus expansion, gamification, authentication or benchmark tuning.

## Requirements

- Every query has a visible as-of date; omitted API dates resolve to UTC today and disclose the assumption. Reviewed edition coverage and historical subset are separate explicitly selected collections. Never extrapolate the 2025 edition into current legal force.
- POST /answer validates question, date and collection; uses the accepted directed graph generation/verifier flow and budget 16. No judge/gold in model context. Model interactions are sequential; concurrent answer requests return busy. Secrets and provider prompts/raw responses stay on the Python server.
- Browser renders released claims with clickable supplied citations; citations open exact reviewed passages, provenance, review status and half-open coverage. Render source/model text as text, never HTML. Reject unsafe source URL schemes.
- Rejected claims remain visibly withheld in a separate section with verification flags. Surface abstention, unknown coverage, provider failure, partial context and assumed dates without asserting success.
- GET /catalog, /article and /history expose deterministic reviewed graph data, including absent and unknown states, sourced change events, expiry/revival and future-relative-to-query annotations. Never assemble excerpts into complete article text.
- Responsive keyboard-accessible layouts, labeled controls, loading/error/empty states; changing date/collection clears stale answer and selected evidence. Concurrent/stale browser responses cannot overwrite a newer view.
- Local deployment only: loopback Python HTTP listener, Next same-origin proxy, JSON-only bounded POSTs and origin checks; no credentials in NEXT_PUBLIC variables or browser bundles. Graph browsing loads without provider/database availability; answer runtime loads lazily.

## Acceptance and evals

1. Offline API tests cover request/date validation, unknown coverage, safe response projection, withheld claims, default date, busy status, dependency errors and deterministic history; no model or database calls in tests.
2. Vitest tests cover date/collection changes clearing answers, citation resolution/safe URLs, provider/error/withheld states and timeline rendering. Browser checks exercise actual HTTP routes with synthetic fixtures, keyboard flow and mobile overflow; no invented real legal text.
3. Production Next build and TypeScript checks pass. A local reviewed graph smoke verifies Article 6 at 2010-04-19 and history with original hashes, without model calls. Unknown coverage makes zero generation calls. No new model benchmark or human-gold approval is required for deterministic UI presentation.
4. Freeze hashes for earlier generation/retrieval and all benchmark source files remain unchanged except explicit acceptance/review labels. No public distribution of raw legal passages or model outputs.
5. Record actual validation evidence and limitations before acceptance. No Spec 008 until this spec passes.
