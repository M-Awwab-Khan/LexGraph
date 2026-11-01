# Spec 006 resume checkpoint

Stopped at the owner’s explicit request on 2026-10-14T18:09:03.562949+00:00.
The evaluation process was terminated and exited with code 143. No retries were started.

Batch: `results/runs/generation-test-20261014T164952Z-9b212981`.
Completed attempt files by panel/system: `{"fresh/directed": 8, "historical/graph_v1": 43, "historical/plain_flat": 43}`.
Last observed live provider attempt counter: 262. This is not a billing total.

The owner approved development calibration with the verifier/judge disagreement documented. Approval is recorded in `docs/reviews/generation-calibration-owner.json`.
Held-out evaluation remains incomplete; provider failures and pending judgments remain recorded. Completed attempts, including failures, must not be silently repeated or replaced.

Resume only when the owner requests continuation:
```sh
.venv/bin/python scripts/run_generation_evaluation.py --split test --batch results/runs/generation-test-20261014T164952Z-9b212981
```

Keep frozen generation/verifier/evaluation code and configuration unchanged. The runner resumes from immutable saved attempts; an interrupted case may still require model calls.
After completion, prepare the held-out review audit, distinguish provider failures from quality metrics, and obtain required owner review before accepting Spec 006. Do not start Spec 007 yet.

## Resumed

Owner requested continuation on 2026-10-15T12:12:29.796956+00:00. Docker Desktop and the existing database container were started; the same batch resumed after validating its frozen configuration and approval gate. The 94 saved attempts loaded with zero new model calls. Remaining held-out calls are running sequentially.

## Second continuation

At 2026-10-15T15:36:51.625665+00:00, the previous execution process was no longer present. Saved attempts: historical graph 43, historical flat 43, fresh directed 149, fresh routed flat 55 (290 total). Resumed the exact frozen batch with a detached process and an ignored local log. Its current PID/log are recorded in the batch’s `active-execution.json`. Completed attempts and failures remain immutable; the resumed invocation’s model counter starts again at zero.

## First-pass held-out execution complete

At 2026-10-15T17:46:11.192570+00:00, all 533 first-pass attempts completed. Results: `results/generation-test.json`. Five reports replay exactly with zero live calls: 477 complete pipelines, 23 generation/support-only replays with failed judgments preserved, and 33 explicitly unreplayed pipeline failures. All database fingerprints match development; all 14 prior benchmark sources remain unchanged.

A separate single-attempt sequential follow-up for 26 failed judge requests is running. It never regenerates answers or retries the 33 pipeline failures. Resume this follow-up with `.venv/bin/python scripts/followup_generation_judgments.py --batch results/runs/generation-test-20261014T164952Z-9b212981`; immutable follow-up attempts prevent repetition. Its target is the batch’s `judge-followup-v1` directory and `results/generation-test-judge-followup.json`. After completion, include original required review cases in the follow-up pack, prepare a separate review audit using `--output`, update the benchmark and acceptance metadata, and request owner judgment review. Spec 007 remains blocked on Spec 006 acceptance.

## Ready for owner judgment review

All 533 attempts, five-report cache replay and a separate 26-request judge follow-up are complete. Follow-up preserved all generated answers and 33 pipeline failures. Two fresh directed judgments (fresh/042, fresh/139) remain unavailable after the single follow-up; do not silently repeat it. All follow-up scores/reports independently recompute. The review pack is `results/runs/generation-test-20261014T164952Z-9b212981/judge-followup-v1/owner-review.md` (158 cases; 27 verifier/gold-judge disagreements), bound by its review-template hash. Benchmark: docs/benchmark-comparison.md. Await owner review; resolve the two missing judgments explicitly before final acceptance. Do not start Spec 007. No model evaluation process should be running.

## Owner approval and two completed retries — 2026-10-16

Owner explicitly approved the available judgments (record: docs/reviews/generation-heldout-owner.json) and authorized retrying the two missing judges. Two sequential calls succeeded in `results/runs/generation-test-20261014T164952Z-9b212981/judge-followup-v1/judge-followup-v2`. No generated answers or pipeline failures changed. Fresh full-denominator accuracy is now graph 243/298 (81.5%), routed flat 270/298 (90.6%), plain flat 255/298 (85.6%), with 15/2/1 pipeline failures respectively. The two new judgments require supplemental human review; no need to review the previous 158 cases again. Pack: `results/runs/generation-test-20261014T164952Z-9b212981/judge-followup-v1/judge-followup-v2/owner-review.md`. Spec 007 has not started.

Spec 006 accepted on 2026-10-16 after explicit owner approval of the two supplemental judgments (docs/reviews/generation-heldout-v2-owner.json). All review gates are satisfied. Historical first-pass/v1 pending records remain immutable; final conditional v2 has no missing judgments. All 33 pipeline failures and measured limitations remain. Proceed to Spec 007.
