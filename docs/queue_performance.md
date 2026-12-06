# Durable queue performance

Environment: Intel Core i5-1335U (10 cores / 12 logical processors), 16,806,252,544 bytes physical memory, Windows 11 build 26300, Python 3.13.5, local disk. Model inference was idle during these repeated queue runs. Storage device model and background OS activity were not controlled.

## Repeated optimized runs

Five repetitions for every workload/worker combination; 11,000 total calls. Variable 8-48 turn synthetic conversations, seed 91823, admission capacity 32, durable SQLite WAL with synchronous=FULL. The benchmark includes generation, admission, monitoring, parsing, offline auditing, serialization and transactional result persistence. It excludes model inference. Connections are reused per thread and closed at scope exit.

| Calls/run | Workers | Mean calls/s | Bootstrap 95% interval for mean |
| --- | --- | ---: | --- |
| 100 | 1 | 86.4 | 75.4-97.8 |
| 100 | 4 | 67.9 | 56.6-81.2 |
| 1000 | 1 | 83.8 | 81.6-86.2 |
| 1000 | 4 | 68.1 | 61.6-74.9 |

Intervals use 2,000 bootstrap resamples of five repetitions (seed 423). Five repeats are limited evidence; these are not production SLA bounds. The producer is a separate thread of work; worker counts refer to audit consumers.

## Interpretation

At 10x volume, one-worker throughput remained approximately stable (86.4 to 83.8 calls/second). Four workers did not improve throughput (67.9 to 68.1 calls/second across volumes) and were slower than one worker. SQLite serializes writes, while producer admission and per-record status monitoring add overhead; this workload does not benefit from assuming linear thread scaling. A single offline worker is the measured efficient configuration on this host.

Every completed run persisted exactly its input count with all jobs done. Peak unfinished work was at most 32; backpressured producers retried rather than overfilling the queue. The 1,000-call runs produced 86.9% REVIEW reports, exposing human-work demand. More workers sometimes reduced queue waiting without improving total throughput; per-run timings are retained.

## Partial baseline and optimization

The original design opened a new SQLite connection per operation. All seven completed observations before interruption are preserved in `queue_baseline_partial.json`; the eighth run was stopped to change the implementation. Completed 1,000-call observations ranged from 10.6 to 13.0 calls/second. After scoped connection reuse, every measurement was restarted. This comparison supports investigating connection lifetime but is not a controlled paired speedup estimate: host load and ordering can differ. FULL synchronous durability was retained.

## Model and scale boundary

The separate two-worker CPU inference-plus-storage probe completed four calls in 110.624 seconds. It predates the connection optimization and is preserved as observed. Its 0.03616 calls/second is far below the 1.157 calls/second daily average target. The optimized offline queue result cannot substitute for semantic production capacity. Faster inference, independent quality calibration and peak-arrival deployment testing remain necessary.

## Reproduce

`python benchmarks/queue_load.py` runs the repeated workload and writes `benchmarks/queue_results.json`. `python benchmarks/model_queue.py` runs the separate real-model contention probe. Raw environment, per-run records, backpressure counts and confidence intervals accompany the summaries.
