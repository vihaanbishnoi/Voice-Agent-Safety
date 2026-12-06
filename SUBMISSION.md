# Problem 4 — AI Voice Agent Safety & Invariant Verification

Candidate Name: Vihaan Bishnoi

Institution & Roll Identifier: VIT Vellore, Vellore | 23BCE0468

GitHub Repository: https://github.com/vihaanbishnoi/Voice-Agent-Safety

Target Commit Hash: **Recorded in accompanying submission receipt**

Run `python scripts/submission_receipt.py` after the final clean commit to generate the exact SHA and an archive. This avoids a self-referential commit hash. User-confirmed deadline: December 6, 2026, 2:00 PM IST.

## 1. Problem Definition

VoiceGuard audits voice-agent conversations for policy violations at a target scale of 100,000 daily calls. It separates transcript claims from backend evidence and exposes uncertainty through PASS/REVIEW/FAIL. It is a working prototype, not regulatory certification.

## 2. Solution Approach with Use Case

An operator supplies transcript JSON and optional backend exports. The engine validates sessions, grounds candidate events, checks policies, and produces evidence-backed reports. A trusted financial disclosure following failed authentication produces FAIL; an unsupported payment claim produces REVIEW. `make run` or `python -m src.demo` audits eight fictional calls offline in well under three minutes, without package installation, API keys, or model downloads.

## 3. User Interface Design

The offline HTML dashboard provides session search, verdict filters, evidence excerpts, transcripts, policy/input hashes, model provenance, and per-check coverage. Desktop and mobile layouts are verified. JSON reports support integration; an inbox watcher supports continuous local auditing.

## 4. System Architecture & Technical Approach

Immutable Python dataclasses represent sessions, events, and evidence spans. Versioned JSON-subset YAML configures nine checks across temporal, deterministic, semantic, and reliability modules. Indexed timelines enforce account-scoped authentication expiry and transaction-specific payment evidence. Optional HMAC-SHA256 verifies backend-export integrity before parsing. Bounded Qwen3 4B grounding validates structured labels and exact quotes; failed batches fall back explicitly. The model digest and prompt are pinned. Optional PCM WAV analysis measures energy and clipping; it does not transcribe speech.

## 5. Invariants, Concurrency & Edge Conditions

Transcript flags cannot grant backend trust. Unknown/equal timestamps cannot prove strict precedence; later success cannot erase earlier violations. Different accounts or transactions cannot authorize one another. Missing evidence produces REVIEW. Model output cannot erase trusted observations. Batch processing isolates sessions, preserves order, bounds pending work to twice the worker count, and writes outputs atomically. Tests cover scope isolation, expiry boundaries, signature tampering, malformed input, Unicode evidence, model failure, concurrency, and dashboard injection.

## 6. Empirical Benchmarks & Performance Metrics

All 110 tests passed locally and in the digest-pinned Linux container; 300 randomized timing diagnostics passed. A seeded 100,000-call workload processed 2,798,865 turns in 285.7 seconds: 350 calls/second, 35.2 MB peak resident memory, zero record errors. This includes generation, parsing, offline auditing, and serialization; model inference and report persistence are excluded. Separate 250/2,500-call measurements record latency and one/four-worker behavior.

On 40 authored English/Hindi/Arabic cases frozen before inference, Qwen improved micro-F1 from lexical 27.0% to 72.1%; precision was 64.7%, recall 81.5%, and 39/40 model responses passed validation. Failures remain included. Model latency was 15.67 seconds median and 21.69 seconds p95 per case; bootstrap F1 interval was 58.8–83.3%. All three coercion examples were missed. This small authored set is not independent production evidence. The optional eight-call CPU model demo took 265.35 seconds with one timeout fallback; only the default offline path meets the three-minute demonstration target.

## 7. Trade-Off Analysis & Scalability Limits

PASS applies only to completed selected checks, not universal safety. Card/email detection has a deliberately narrow scope. CPU inference, false positives, review capacity, and storage constrain production deployment. Threads bound work without guaranteeing CPU speedup. Next steps are independently labeled real-call evaluation, improved coercion detection validated on new data, GPU inference, durable queues, key management, and peak-arrival testing. India/UAE configurations are illustrative policies. Speech recognition, diarization, and live telephony integration remain outside scope.

## 8. AI Assistance Audit Log

OpenAI Codex assisted with code, tests, documentation, and tool use. Actual AI-generated errors included accepting unrelated payment successes and overstating speech overlap. Diagnosis led to exact transaction/account correlation and interval-intersection calculations, with regression tests. The audit log records these corrections, earlier Phi timeouts, Qwen setup, frozen evaluation, measured failures, and deployment checks. Commit-pinned CI is configured; remote execution requires publication. The final receipt identifies the exact archived commit.
