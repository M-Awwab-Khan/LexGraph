# Implementation Plan: Evaluation set and harness

**Status:** Offline implementation complete after Spec 001 acceptance.
**Spec:** [spec.md](spec.md).

## Constitution check

All QA product outputs remain evidence-only. The offline no-retrieval control is
isolated and labeled as a research comparison required by the handoff. Gold
citations resolve to reviewed dated evidence; unknown dates/coverage quarantine
cases; no gold legal judgment is agent-approved. Smoke checks are deterministic
and paid-model comparisons wait for provider/budget configuration.

## Approach

Use Python with pytest. Start with raw dataset snapshot/normalization, provenance
and benchmark edition alignment. Author gold from approved evidence, not from
website display text or unverified spike IDs. Review and freeze a grouped split
before result inspection. Define adapter input/output JSON and run manifests;
use fixture adapters to implement deterministic citation/date validation and
metric aggregation. Claim support and answer accuracy require an auditable judge
and human rubric; do not label ID resolution as semantic verification.

## Validation and deliverables

Produce the acquired/reconciled dataset manifest, 40–60 owner-approved originals,
gold validator, deterministic fixture smoke harness, common adapter contract,
versioned rubric, frozen split and sample result report clearly labeled fixture
results. Check SC-001–007. Real no-retrieval/flat/graph runs are connected later
when those systems and provider configurations exist. No fabricated real scores.

## Stop

Report offline acceptance and exclusions to the owner before starting Spec 003.
Spec 001 acceptance and all 50 original gold approvals are recorded. Real system
adapters, judge calibration and model-output human review belong to later runs.
