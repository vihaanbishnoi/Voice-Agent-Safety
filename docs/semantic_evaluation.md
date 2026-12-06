# Semantic evaluation

Authored evaluation-only set frozen before first Qwen inference. Not an independent external benchmark. The earlier 14-case diagnostics remain development data. No prompt tuning on these results.

The corpus and grounding prompt were committed in `3b275f1` before first Qwen inference. Results were retained without prompt tuning. Model identity and prompt digest are in `models/grounding.lock.json`; per-case predictions are in `benchmarks/semantic_results.json`.

| Metric | Lexical baseline | Qwen3 4B |
| --- | ---: | ---: |
| Precision | 50.0% | 64.7% |
| Recall | 18.5% | 81.5% |
| Micro-F1 | 27.0% | 72.1% |
| Exact-match cases | 17/40 | 24/40 |

Qwen produced 22 true positives, 12 false positives and five false negatives. Its macro-F1 was 74.5%. The session-bootstrap 95% micro-F1 interval (1,000 resamples, seed 6741) was 58.8–83.3%; this reflects sampling uncertainty, not domain shift.

## Language slices

| Language | Cases | Model micro-F1 |
| --- | ---: | ---: |
| en | 24 | 74.3% |
| hi | 8 | 61.5% |
| ar | 8 | 76.9% |

These slices are too small for robust cross-language ranking.

## Failure analysis

- All three coercion positives were missed (0/3 recall); coercion cannot be treated as solved.
- Twelve false-positive labels remain, so model candidates require human review rather than automatic violation confirmation.
- `semantic-029` failed output validation and fell back to lexical grounding. It remains a false negative in reported metrics. The recorded exception is ValueError; the raw response was not retained, so a narrower failure cause is not asserted.
- Single-turn evaluation does not establish long-conversation context quality. Six previous turns are a bounded context window, not complete session memory.

## Runtime and end-to-end evidence

CPU inference latency: median 15.67 seconds, p95 21.69 seconds per evaluation case. Structured responses were valid in 39/40 cases. The separate eight-call model demo finished in 265.3494 seconds: 3 FAIL, 4 REVIEW, 1 operations-scope PASS. Seven sessions had complete model classification; the operations-only session timed out and used fallback. Its PASS is valid only for selected timing/repetition checks, which do not depend on model coverage.

The optional model demo exceeds three minutes on this host. The default offline demo is the required fast execution path; model download and inference are optional. Neither authored accuracy nor synthetic throughput establishes production readiness.
