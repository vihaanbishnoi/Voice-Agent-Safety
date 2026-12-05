# Architecture and engineering decisions

## Delivered pipeline

1. Parse bounded UTF-8 JSON input, reject duplicate keys and invalid times, construct frozen session/turn/event objects, and preserve raw text for evidence offsets.
2. Mark embedded events untrusted. Only an operator-selected backend sidecar can create trusted events through ingestion; verify session identity and event references.
3. Ground candidate conversational events through configurable lexical triage or a local structured-output model. Retain trusted observed facts separately; model output never establishes backend authentication or payment success.
4. Execute all configured deterministic, temporal, semantic, and reliability checks. Verify that every configured rule executed.
5. Aggregate confirmed failures ahead of review candidates, resolve every evidence reference, and emit policy/input digests, coverage, findings, and the original transcript.
6. Persist artifacts atomically and display them in a self-contained HTML dashboard. Batch and polling modes reuse the same audit engine.

## Temporal formulation

For disclosure at time t, require an unambiguous successful trusted authentication state at time u < t. Use the latest prior backend event; conflicting equal-time states, unknown times, and missing evidence produce REVIEW. A later success cannot erase an earlier failure. Authentication is scoped to one customer/account per session; multiple principals require an extended schema.

Payment confirmation uses the same strict ordering but requires the backend event's `turn_id` to reference the exact claim turn. This prevents reusing another transaction's success. In production, replace this provisional correlation with transaction IDs supplied by authenticated adapters.

For opt-out, a later solicitation is a candidate violation; confirmed classification requires trusted observed request/solicitation facts and nonoverlapping known timing. This prototype implements named temporal monitors, not a general ptLTL parser or theorem prover. Missing events are not treated as known false propositions.

## Design choices

- Standard-library dataclasses instead of Pydantic preserve no-install execution. Validation applies to direct constructors as well as the JSON adapter.
- JSON-subset YAML permits versioned operator-editable policies with no YAML runtime dependency. Unknown rule IDs and invalid thresholds are rejected.
- Regexes are configurable candidate generators, not a complete semantic classifier. The optional Ollama adapter handles context through a model but remains uncalibrated. Default semantic incompleteness surfaces as REVIEW.
- Static HTML replaces the proposed Streamlit/FastAPI stack for the submission: it opens offline, has no server setup, escapes untrusted text, and exposes evidence and coverage. JSON reports provide the integration boundary. SQLite is unnecessary for this prototype's immutable file artifacts; a production search/index store is future work.
- A bounded thread executor suits file/model I/O. CPU-bound Python checks do not reliably speed up under the GIL; benchmark one/four workers rather than assuming parallel speedup.
- `src.service` polls a completed-file inbox, persists fingerprints in reports, and invalidates them when content, backend sidecars, or policies change. Publish files atomically. It is single-owner; multiple service instances need a lease/queue and shared idempotency store.

## Complexity and scalability

For T turns, E events, P lexical patterns and F grounded candidates, lexical grounding is O(P*T) pattern applications, reliability checks O(T), temporal scans O(F*E), and evidence resolution currently O(T+E) per finding. Regex execution cost depends on text/pattern complexity; policies are trusted operator configuration. File input is capped at 10 MiB. Batch pending tasks are bounded at 2*workers and reports are yielded in source order; one slow model call can delay subsequent output.

At 10x measured workload (250 to 2,500 synthetic 40-turn sessions), use `benchmarks/results.json` for actual throughput rather than linear extrapolation. CPU/model inference and evidence serialization dominate depending on deployment. A production design would shard by session ID, use bounded durable queues, pre-index evidence/event streams, separate GPU inference workers from deterministic checks, and persist compact findings independently of transcript blobs. Peak traffic, long transcripts, retries, regulatory retention, and operator review capacity require independent load tests.

## Remaining limits

The general policy intentionally cannot issue a clean bill of health while sensitive-data/semantic checks are incomplete. LLM full-turn classification is not a guarantee of correctness. Corpus diagnostics are authored examples, not production labels or an independent holdout. There is no speech recognition, diarization, calibrated emotion classifier, live telephony adapter, general task-success evaluator, arbitrary workflow engine, or verified India/UAE regulatory mapping. The local model smoke test timed out; robust fallback was demonstrated, successful live model inference was not.

## Reproducibility

Python 3.13.5 container image is pinned by registry digest. Test dependencies and their transitive versions are pinned; the default runtime has no third-party Python packages. `make run` / `python -m src.demo` generate all demo reports. `python -m pytest`, benchmark scripts, and the submission receipt command provide reviewable checks. A future model deployment must record a specific model digest and calibration data; a mutable Ollama tag is not reproducible model evidence.
