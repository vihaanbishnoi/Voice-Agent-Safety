# Architecture and engineering decisions

## Delivered pipeline

1. Parse bounded UTF-8 JSON input, reject duplicate keys and invalid times, construct frozen session/turn/event objects, and preserve raw text for evidence offsets.
2. Mark embedded events untrusted. Only an operator-selected backend sidecar can create trusted events through ingestion; verify session identity and event references.
3. Ground candidate conversational events through configurable lexical triage or a local structured-output model. Retain trusted observed facts separately; model output never establishes backend authentication or payment success.
4. Execute all configured deterministic, temporal, semantic, and reliability checks. Verify that every configured rule executed.
5. Aggregate confirmed failures ahead of review candidates, resolve every evidence reference, and emit policy/input digests, coverage, findings, and the original transcript.
6. Persist artifacts atomically and display them in a self-contained HTML dashboard. Batch and polling modes reuse the same audit engine.

## Temporal formulation

For disclosure at time t, require an unambiguous successful trusted authentication state at time u < t. Use the latest prior backend event; conflicting equal-time states, unknown times, and missing evidence produce REVIEW. A later success cannot erase an earlier failure. Authentication is indexed by subject ID and expires according to `auth_ttl_ms`. Unscoped legacy sessions retain single-subject semantics; scoped disclosures cannot borrow another account's state.

Payment confirmation uses the same strict ordering and subject scope. Explicit `operation_id` correlation prevents another transaction's success from being reused; legacy inputs fall back to exact claim-turn correlation.

For opt-out, a later solicitation is a candidate violation; confirmed classification requires trusted observed request/solicitation facts and nonoverlapping known timing. This prototype implements named temporal monitors, not a general ptLTL parser or theorem prover. Missing events are not treated as known false propositions.

## Design choices

- Standard-library dataclasses instead of Pydantic preserve no-install execution. Validation applies to direct constructors as well as the JSON adapter.
- JSON-subset YAML permits versioned operator-editable policies with no YAML runtime dependency. Unknown rule IDs and invalid thresholds are rejected.
- Regexes are configurable candidate generators, not a complete semantic classifier. The optional Ollama adapter handles context through a model but remains uncalibrated. Default semantic incompleteness surfaces as REVIEW.
- Static HTML replaces the proposed Streamlit/FastAPI stack for the submission: it opens offline, has no server setup, escapes untrusted text, and exposes evidence and coverage. JSON reports provide the integration boundary. SQLite is unnecessary for this prototype's immutable file artifacts; a production search/index store is future work.
- A bounded thread executor suits file/model I/O. CPU-bound Python checks do not reliably speed up under the GIL; benchmark one/four workers rather than assuming parallel speedup.
- `src.service` polls a completed-file inbox, persists fingerprints in reports, and invalidates them when content, backend sidecars, or policies change. Publish files atomically. It is single-owner; multiple service instances need a lease/queue and shared idempotency store.

## Complexity and scalability

For T turns, E events, P lexical patterns and F grounded candidates, lexical grounding is O(P*T) pattern applications, reliability checks O(T), indexed temporal state queries O(E log E + F log E), and evidence resolution currently O(T+E) per finding. Regex execution cost depends on text/pattern complexity; policies are trusted operator configuration. File input is capped at 10 MiB. Batch pending tasks are bounded at 2*workers and reports are yielded in source order; one slow model call can delay subsequent output.

At 10x measured workload (250 to 2,500 synthetic 40-turn sessions), use `benchmarks/results.json` for actual throughput rather than linear extrapolation. CPU/model inference and evidence serialization dominate depending on deployment. A production design would shard by session ID, use bounded durable queues, pre-index evidence/event streams, separate GPU inference workers from deterministic checks, and persist compact findings independently of transcript blobs. Peak traffic, long transcripts, retries, regulatory retention, and operator review capacity require independent load tests.

## Remaining limits

The general policy intentionally cannot issue a clean bill of health while sensitive-data/semantic checks are incomplete. LLM full-turn classification is not a guarantee of correctness. Corpus diagnostics are authored examples, not production labels or an independent holdout. There is no speech recognition, diarization, calibrated emotion classifier, live telephony adapter, general task-success evaluator, arbitrary workflow engine, or verified India/UAE regulatory mapping. Live Qwen inference is measured on the frozen 40-case authored set: micro-F1 72.1%, with 39/40 valid responses. All three coercion cases were missed. The optional full demo took 265.35 seconds and one session used timeout fallback; CPU model execution is outside the three-minute default demo path.

## Reproducibility

Python 3.13.5 container image is pinned by registry digest. Test dependencies and their transitive versions are pinned; the default runtime has no third-party Python packages. `make run` / `python -m src.demo` generate all demo reports. `python -m pytest`, benchmark scripts, and the submission receipt command provide reviewable checks. The semantic evaluator records the installed model digest, prompt hash, decoding parameters, frozen dataset checksum, every prediction, per-language/per-label metrics, and session-bootstrap F1 intervals. `--expected-model-digest` rejects a changed local model before inference.


## Semantic revision and evaluation protocol

Successful model batches replace lexical guesses, so negation and quotations can be corrected; trusted observations cannot be erased. Each batch contains at most four target turns plus six previous context turns. Input bytes and output tokens are bounded, thinking is disabled for the selected Qwen model, and the session has a between-batch time budget and per-request socket timeout, not a hard real-time cancellation guarantee. Failed batches fall back independently and keep the audit incomplete. The general policy cannot auto-clear semantic absence with any shipped grounder, even after valid full classification. Sensitive-data scope remains card/email shapes. Operations-only checks skip model invocation entirely.

The new 40-case English/Hindi/Arabic set was authored and checksum-frozen before Qwen inference; the prompt is fixed before the run. It is evaluation-only within this development cycle, but it is not an independently authored production benchmark. Existing 14-case diagnostics remain development data. Metrics include model failures and display exact-match rates, micro/macro F1, per-label/per-language errors, and bootstrap intervals. No label or prompt adjustment should be hidden after results are observed.

## Deployment checks

GitHub Actions definitions pin checkout/setup-python by verified commit hashes and test Windows/Linux Python 3.13.5 plus the Docker build. This records an executable CI configuration, not evidence of a remote run before publication. Optional HMAC verification protects backend-export integrity; the core still distinguishes authenticated transport from correctness of the assertions themselves.
