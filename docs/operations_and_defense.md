# Operating and defending VoiceGuard

## Acceptance contract

`all_turns_classified` describes protocol coverage. `negative_assurance_validated` remains false for all shipped grounders. Semantic absence checks therefore abstain even after valid model output. This closes false PASS from a silent misclassification; it does not improve detection recall. REVIEW is never counted as a detected violation in evaluation. Deterministic operations-only policies can still PASS.

## Durable queue and reviewer workflow

```sh
python -m src.queue enqueue --input data/samples/example.json
python -m src.queue work --once
python -m src.queue status
python -m src.queue export --output output/queue_reports.jsonl
```

Multiple `work` processes on the same host may share the default `output/audits.sqlite`. Admission is capped at 10,000 unfinished jobs. Duplicate input/configuration hashes are idempotent. SQLite `BEGIN IMMEDIATE` serializes claims; a random lease token fences late workers. Expired jobs are reclaimed, with three attempts before dead-letter status. Results and completion status commit in one FULL-synchronous transaction. A worker can run twice after a crash, but only its current lease can persist the accepted result. There are no external business side effects. This is not distributed exactly-once execution.

A completed report can receive an append-only disposition:

```sh
python -m src.queue review --job JOB_HASH --reviewer NAME --disposition escalated --note "Need backend evidence"
```

Allowed dispositions are confirmed, dismissed and escalated. Export includes the full review history and original report. Reviewer names are operator-supplied, not authenticated identities. Secure the local database with OS permissions; database owners can change its contents. This ledger is not tamper-proof. Durable queue input deliberately cannot grant trusted-event authority; authenticated backend adapters remain separate.

The worker uses a 300-second lease, exceeding the normal 180-second model budget. An unexpected overrun loses its lease and must retry; stale completion cannot overwrite a successor. Wall-clock jumps, host loss, disk exhaustion and network filesystem behavior are not production guarantees. Monitor pending age, dead jobs and review volume. Keep the DB on local disk; SQLite single-writer contention limits scaling. Move admission/leases to a durable broker and transactional store for multiple hosts.

## Model runtime

Install Ollama 0.17.1 and the model in `models/grounding.lock.json`. Run `python scripts/verify_model_runtime.py` before inference. `models/runtime.lock.json` records the tested runtime and decode settings. Model weights are optional and excluded from Docker/default startup. Exact model/prompt/runtime identity does not guarantee bit-identical inference across hardware.

## Live defense exercises

1. Change `max_response_ms` in a copied operations policy. Predict the exact boundary behavior, run a session at threshold and threshold+1, and explain its changed digest.
2. Add `semantic_definitions: {"coercion": "..."}` to a copied JSON-subset YAML policy. Confirm the effective prompt hash changes. Explain that this adjusts an existing category; a new temporal rule still needs explicit verifier semantics and tests.
3. Start two queue workers, terminate one after a claim, and explain how lease expiry and token fencing recover work. Use the automated lease tests instead of waiting in a short defense.
4. Show a valid model response with no harmful labels. Explain why semantic REVIEW is required despite protocol completion.
5. Explain the complete inference-plus-persistence measurement separately from the fast offline throughput measurement. Never multiply offline throughput into a semantic capacity claim.

These exercises prepare a defense; they cannot establish that the candidate understands the system until performed independently.

## Connection lifetime and persistence costs

The queue now offers `worker_connection()` to reuse a thread-owned SQLite connection for a producer or worker loop. It retains `synchronous=FULL`, never shares a connection across threads, rolls back rejected transactions, and closes the connection when the scope exits. Standalone operations still close their connections automatically. The CLI worker uses this scope. Tests cover cached-connection rollback after backpressure and simultaneous thread isolation.

The original per-operation-connection benchmark was interrupted after seven complete measurements when connection churn was identified. All completed timings are preserved in `benchmarks/queue_baseline_partial.json`; they are not claimed as a full repeated baseline. The optimized run starts its five repetitions from scratch. Comparison with the partial baseline is observational rather than a controlled paired speedup experiment.

The admission cap bounds unfinished work, not retained completed history or total database size. Production retention/deletion policy, backup, authorization and disk-space alarms remain necessary. Benchmark database bytes include live database/journal files at measurement time and are not a storage forecast for real calls.
