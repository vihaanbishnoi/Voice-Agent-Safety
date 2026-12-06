# Validation record

The measurements below are the preserved engine 1.1 baseline. Engine 1.2 results, durable queue measurements and human-reviewed multi-turn evaluation are recorded separately as they complete.

## Executed checks

- Windows Python 3.13.5: **110 tests passed in 7.69 seconds** on the final regression run.
- Digest-pinned Linux container: **110 tests passed**; container demo completed in 0.0229 seconds after startup (image download/build excluded).
- Default offline demo: eight sessions, **3 FAIL / 4 REVIEW / 1 scoped PASS**, **0.0411 seconds** on the final local run. No model or dependency download is needed.
- Qwen3 4B: all 40 frozen evaluation cases processed; 39 responses validated, one explicit fallback. Micro-F1 72.1%, precision 64.7%, recall 81.5%. See [full error analysis](semantic_evaluation.md).
- Optional eight-session CPU model demo: 265.3494 seconds, seven sessions fully classified, one timeout fallback. It exceeds three minutes; the default offline demo is the qualifying path. Full reports are retained in `benchmarks/semantic_demo_results.json`.
- JSONL ingestion isolates malformed records and downgrades embedded trust flags.
- Headless Edge checks desktop verdict filtering and 390-pixel mobile layout; screenshots were inspected during development.
- Commit-pinned Windows/Linux/Docker CI is defined but has not run remotely.

## Final offline measurements

`benchmarks/results.json` records source/policy digests and environment. Each call has 40 turns. Measurements include validation, lexical grounding, nine general-policy checks, and JSON serialization, excluding model/audio inference and report persistence.

| Calls | Workers | Seconds | Calls/second |
| --- | --- | --- | --- |
| 250 | 1 | 0.942 | 265.3 |
| 250 | 4 | 0.358 | 698.3 |
| 2500 | 1 | 3.875 | 645.2 |
| 2500 | 4 | 3.645 | 685.9 |

Serial latency: median 1.058 ms; p95 2.754 ms; p99 4.791 ms. Separate tracemalloc peak: 392,077 bytes (Python allocations only).

The 250-call one-worker run was substantially slower per call than the larger run; these are individual observations on a shared host, not repeated-run confidence estimates. Four-worker throughput at 10x volume was approximately stable (698 to 686 calls/second). Do not infer a universal thread speedup or production SLA.

## Daily-volume stress run

`benchmarks/stress_results.json`: seed 91823, 100,000 calls, 2,798,865 turns, four workers, 285.712 seconds, 350.003 calls/second, 35,188,736 bytes peak process resident memory. Results: 13,123 FAIL, 86,877 REVIEW, zero ERROR. Input is generated lazily and reports are serialized then discarded. This does not measure persisted output, semantic inference, or real peak arrivals.

## Diagnostic boundaries

All 300 randomized response-delay cases passed. The separate 14-case development opt-out diagnostic remains TP=4, FP=2, TN=3, FN=5: precision 66.7%, recall 44.4%. These authored examples and the frozen 40-case semantic corpus are not independent production ground truth.

## Packaging

`python scripts/check_submission.py` checks required files, eight numbered sections and the 800-word cap. `python scripts/submission_receipt.py` requires a clean Git tree and archives its exact commit, recording archive SHA-256 and a rendered write-up with the actual SHA. Generated output is ignored and does not alter the frozen commit. Remote publication and coordinator submission are separate actions.
