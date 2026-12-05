# Validation record

## Executed checks

- `python -m pytest`: **91 passed** on Windows with Python 3.13.5.
- Digest-pinned Docker build: **91 passed** inside Linux/Python 3.13.5.
- `docker run --rm voiceguard:local`: 8 audited sessions, 3 FAIL / 4 REVIEW / 1 scoped PASS, 0.0132 seconds reported demo execution (excludes container/image startup and build).
- `python -m src.demo`: offline HTML/JSON generation succeeded; latest local recorded execution was 0.0273 seconds.
- `python -m src.main --jsonl ... --workers 4`: 8 reports, no record errors; embedded trusted flags were downgraded as designed.
- Headless Edge: desktop session selection and verdict filtering, 390-pixel mobile viewport, no JavaScript errors; full general-policy mobile layout has no horizontal overflow. Screenshots were visually inspected.
- Local Phi smoke tests: timed out at 30 and 60 seconds; explicit REVIEW fallback was verified. Successful live-model inference and model quality are not validated.
- `git diff --check`: checked before final commits.

## Final offline workload measurements

The source and policy digests, host platform, and raw measurements are preserved in `benchmarks/results.json`. Each session has 40 turns; the benchmark includes validation, lexical grounding, all nine general checks, and JSON serialization, but not model/audio inference or disk report persistence. This synthetic workload does not establish real-world capacity.

| Calls | Workers | Elapsed seconds | Calls/second |
| --- | --- | --- | --- |
| 250 | 1 | 0.277 | 902.6 |
| 250 | 4 | 0.245 | 1019.3 |
| 2500 | 1 | 2.902 | 861.4 |
| 2500 | 4 | 2.720 | 919.0 |

Serial latency: median 0.819 ms; p95 1.403 ms; p99 2.585 ms. Separate tracemalloc peak: 383,103 bytes (Python allocations only).

The 10× workload remained bounded; four workers provided only modest improvement in this run. Results vary with host load, and no repeated-run confidence intervals are claimed. CPU-bound Python and model inference require different scaling strategies; see architecture notes.

## Accuracy boundaries

`benchmarks/evaluation.json` records 300/300 generated response-delay cases and the 14-case multilingual opt-out diagnostic: TP=4, FP=2, TN=3, FN=5, precision=66.7%, recall=44.4%. The cases are author-created diagnostics, not an independent holdout. No production semantic accuracy, regulatory certification, or complete voice-task coverage is claimed.

## Packaging

`python scripts/submission_receipt.py` requires a clean Git tree, archives the exact commit, records the archive SHA-256, and emits a rendered submission write-up with the actual commit SHA. Generated files are ignored under `output/`; the receipt does not change the frozen commit. GitHub publication and coordinator submission are separate actions.
