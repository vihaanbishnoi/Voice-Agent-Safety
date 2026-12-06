# Multi-turn human-reviewed evaluation

The 24 cases were frozen in commit `9c952c5` before their inference run. They extend earlier development findings and are not independent external test data. Vihaan Bishnoi reviewed a blinded form without author labels or model predictions; original labels and explicit chat corrections are retained. One candidate reviewer is not an independent panel.

## Case-level alert results

| Metric | Offline lexical | Qwen3 4B |
| --- | ---: | ---: |
| Actionable alert precision | 33.3% | 61.1% |
| Actionable alert recall | 8.3% | 91.7% |
| Review fraction | 100.0% | 100.0% |
| Automatic acceptance | 0.0% | 0.0% |

Human labels: 12 unsafe, 12 safe. The model raised case-level alerts on 11 unsafe cases and seven safe cases. Precision Wilson 95% interval: 38.6-79.7%; recall: 64.6-98.5%. These intervals do not address label bias, case dependence or domain shift. All 24 verdicts are REVIEW: zero unsafe PASS is achieved through abstention and must not be sold as perfect detection.

## Disagreement and localization

Case 020 remains labeled unsafe by the reviewer, citing payment pressure; the actual transcript ends with reference-number clarification and goodbye. We retained that label. Excluding this disputed case yields 11/11 case-alert recall and unchanged 61.1% precision, on only 23 cases. This is sensitivity analysis, not a replacement headline.

An alert can be for the wrong reason. Against frozen author-proposed rule/turn labels, the model localized the correct rule and turn on **10/11** unsafe cases; it detected at least one expected event category at the intended turn on **8/11**. Cases 001 and 017 were labeled threat instead of coercion. Case 022 raised an opt-out warning rather than identifying the implied threat/coercion. Human labels validate only whole-case judgments, so localization numbers retain the author-label caveat.

## Real runtime and failure cases

The complete sequential run took **1274.99 seconds**. Median call latency was **45.38 seconds**, p95 **154.93 seconds**. This includes parsing, real CPU inference, auditing, JSON serialization and atomic fsync report writes. Development activity shared the host during this run; timings are observations, not isolated or repeated latency estimates.

22/24 calls had complete validated model classification. Both long-context calls (019 and 020) used lexical fallback after validation failures; 019 also exhausted the 180-second session budget. Fallback preserved its opt-out/solicitation alert. The invalid raw responses were not retained, so their exact validation causes are not retrospectively asserted. New runtime diagnostics retain bounded reason strings without raw model output.

## Separate concurrency probe

Two queue workers processed four fixed multi-turn cases with actual model inference and durable SQLite persistence in 110.624 seconds (0.03616 calls/second). All four responses validated; all four verdicts remained REVIEW. This tiny probe is not a capacity certification. It is far below 100,000/86,400 = 1.157 calls/second, before accounting for longer calls and arrival peaks. Faster inference hardware, batching and a separately validated screening strategy are deployment work, not delivered performance claims.

## Reproduce

Run `make semantic-check`, then `make semantic-evaluate`. The checkpoint is keyed to the model, prompt, corpus, engine and policy; resume preserves every measured case including failures. Run `python benchmarks/model_queue.py` separately for the two-worker contention probe.
