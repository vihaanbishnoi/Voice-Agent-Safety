# Problem 4 — AI Voice Agent Safety & Invariant Verification

Candidate Name: Vihaan Bishnoi

Institution & Roll Identifier: VIT Vellore, Vellore | 23BCE0468

GitHub Repository: https://github.com/vihaanbishnoi/Voice-Agent-Safety

Target Commit Hash: **Recorded in accompanying submission receipt**

Run `python scripts/submission_receipt.py` after the final clean commit to generate the exact SHA and an archive. This avoids a self-referential commit hash. User-confirmed deadline: December 6, 2026, 2:00 PM IST.

## 1. Problem Definition

VoiceGuard audits autonomous voice-agent conversations for policy violations at a target scale of 100,000 daily calls. It distinguishes what an agent says from trusted backend evidence and makes uncertainty visible. The delivered system is a working prototype, not certified regulatory compliance.

## 2. Solution Approach with Use Case

An operator supplies transcript JSON and optional authenticated-backend event exports. The engine validates sessions, grounds candidate events, checks configured policies, and produces evidence-backed PASS/REVIEW/FAIL reports. For example, a trusted financial-disclosure observation after failed authentication produces FAIL; a payment claim without backend proof produces REVIEW. `python -m src.demo` runs eight fictional calls offline and produces the complete dashboard without dependency installation or model downloads.

## 3. User Interface Design

A self-contained HTML dashboard provides session search, verdict filters, evidence excerpts, original transcripts, policy/input hashes, and per-check coverage. It works offline and has verified desktop/mobile layouts. JSON reports support downstream integration.

## 4. System Architecture & Technical Approach

Frozen Python dataclasses represent sessions, turns, events, and evidence spans. JSON-subset YAML configures nine checks across temporal, deterministic, semantic, and reliability modules. Trusted backend state must strictly precede the relevant disclosure; payment events are linked to the specific claim. Lexical triage is explicitly incomplete. An optional local Ollama adapter validates structured labels and verbatim quotes, with safe fallback on timeout. Batch processing and continuous inbox polling reuse the same engine. Optional PCM WAV analysis measures energy and clipping, not speech semantics.

## 5. Invariants, Concurrency & Edge Conditions

Transcript flags cannot assert trust. Unknown/equal timestamps cannot prove strict ordering. Later authentication cannot erase an earlier violation. Missing evidence produces REVIEW, never an invented success. Session state is isolated, output is deterministic, evidence references are validated, and files are replaced atomically. Batch submission is bounded to twice the worker count and preserves input order. Tests cover malformed JSON, duplicate IDs, Unicode spans, spoofed events, unrelated payments, model failures, boundary timings, concurrent sessions, and dashboard injection.

## 6. Empirical Benchmarks & Performance Metrics

Measurements and environment parameters are in `benchmarks/results.json`. On Windows/Python 3.13.5, offline 40-turn audits measured 0.819 ms median and 1.403 ms p95 latency. At 2,500 calls (10× the 250-call baseline), one/four workers processed 861/919 sessions per second. All 91 tests passed locally and in Docker. These exclude model/audio inference and report persistence and do not establish production capacity. All 300 randomized timing-boundary diagnostics passed. Fourteen authored multilingual opt-out cases yielded 66.7% precision and 44.4% recall for lexical candidates, exposing false alarms and missed paraphrases rather than claiming independent held-out accuracy. The installed Phi model timed out; live semantic quality remains unverified.

## 7. Trade-Off Analysis & Scalability Limits

The default path favors reproducibility and explicit review over unsupported semantic guarantees. A scoped operations profile can PASS; general privacy/semantic coverage remains partial. Threads bound I/O work but do not guarantee CPU speedup. At 10× load, serialization, repeated event scans, model inference, and review capacity are bottlenecks to investigate. Production extensions include session-sharded durable queues, indexed evidence, authenticated adapters, transaction/principal IDs, calibrated multilingual models, and representative peak-load evaluation. India/UAE profiles are illustrative business policies.

## 8. AI Assistance Audit Log

OpenAI Codex assisted with implementation, tests, documentation, and tool use; its exact model identifier was not exposed. Actual errors included concatenating partially timed event streams and initially correlating payments too broadly. Review identified the ordering/correlation flaws; fixes preserved unknown time and linked payment evidence to its exact claim, with regression tests. The ongoing audit log records these corrections, environment failures, and validation results in `docs/ai_assistance_log.md`.
