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
