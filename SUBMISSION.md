# Problem 4 - AI Voice Agent Safety & Invariant Verification

Candidate Name: Vihaan Bishnoi

Institution & Roll Identifier: VIT Vellore, Vellore | 23BCE0468

GitHub Repository: https://github.com/vihaanbishnoi/Voice-Agent-Safety

Target Commit Hash: $Format:%H$

Git archive expands this token to the exact source SHA inside the packaged root write-up. Submit the rendered document and receipt. User-confirmed deadline: December 6, 2026, 2:00 PM IST.

## 1. Problem Definition

VoiceGuard audits completed voice-agent conversations against safety and business invariants, targeting a workload of 100,000 daily calls. Its scope is evidence-backed triage, not certified regulatory compliance or proven production semantic capacity.

## 2. Solution Approach with Use Case

Supply transcript JSON and optional operator-selected backend exports; validate, ground events, evaluate policies, and inspect PASS/REVIEW/FAIL evidence. Trusted disclosure after failed authentication produces FAIL; an unsupported payment claim requires REVIEW. `make run` audits eight fictional calls offline without model downloads or runtime dependencies. The default path meets the three-minute target on tested hosts; neural inference is optional and slower.

## 3. User Interface Design

An offline responsive HTML dashboard provides search, verdict filters, transcript evidence and per-check coverage. JSON exports preserve provenance. A durable queue supports reviewer dispositions with an append-only history, retaining original machine judgments. A separate blinded form collects human evaluation labels.

## 4. System Architecture & Technical Approach

Immutable dataclasses represent sessions, scoped backend events and exact evidence spans. Versioned JSON-subset YAML configures nine checks. Indexed timelines enforce account-specific authentication expiry and transaction correlation. Optional HMAC-SHA256 verifies backend-file integrity before parsing. Bounded local Qwen3 4B classification validates labels and quotes; model/runtime identity and prompts are recorded. Operator definitions customize existing semantic categories. Deterministic-only policies skip model invocation. WAV metrics cover signal energy/clipping, not transcription.

## 5. Invariants, Concurrency & Edge Conditions

Transcript flags cannot grant trust; equal/unknown timestamps cannot prove strict precedence. Later success cannot erase earlier violations. Model protocol completion cannot establish semantic absence: shipped semantic grounders abstain rather than silently clear missed harm. Findings and coverage-only review are distinguished. Bounded batch processing isolates sessions. SQLite admission, leases and results are transactional; stale tokens cannot overwrite successors. Expired jobs retry up to three attempts before dead-letter status. Tests cover isolation, expiry, signatures, spoofing, blind model responses, concurrent claims, restart recovery and original-report preservation. Execution is at-least-once, not distributed exactly-once.

## 6. Empirical Benchmarks & Performance Metrics

133 tests passed locally; hosted Windows, Linux and Docker checks validate reproducibility. The preserved 100,000-call offline run processed 2.8 million turns at 350 calls/second and 35.2 MB peak memory, excluding inference/storage. Five repeated 1x/10x durable-queue tests processed 11,000 calls; at 1,000 calls, one/four workers averaged 83.8/68.1 calls/second with bootstrap intervals and at most 32 pending jobs.

The frozen 40-case authored semantic set yielded 72.1% micro-F1 versus lexical 27.0%; all three coercion cases were missed. A separate 24-call blinded candidate review yielded 61.1% case-alert precision and 91.7% recall; all calls remained REVIEW, with zero automatic acceptance. One disputed label and sensitivity results are preserved. Against author-proposed localization labels, correct rule/turn recall was 10/11; expected event-category coverage was 8/11. These are small authored sets, not external validation.

Full multi-turn inference/audit/fsync latency was 45.38 seconds median and 154.93 seconds p95; two long calls required fallback. A separate two-worker model-and-storage probe processed four calls in 110.62 seconds. CPU semantic throughput remains below the daily target.

## 7. Trade-Off Analysis & Scalability Limits

Conservative abstention prevents unjustified clearance but does not remove manual-review demand. False positives, context loss and CPU inference are material limits. SQLite favors inspectable local durability over distributed scaling; single-writer contention and admission overhead constrain speedup. Production work requires faster validated inference, independent real-call labels, review-capacity planning, durable multi-host queues, authenticated operators and peak-arrival tests. India/UAE profiles are illustrative; no live telephony or general policy-language engine is claimed.

## 8. AI Assistance Audit Log

Codex assisted with implementation, tests and documentation. Actual errors included overly broad payment correlation, overstated overlap, conflating model completion with safety assurance, and an incompatible moving CI runner. Diagnosis produced scoped timelines, interval intersections, explicit abstention, pinned compatible CI platforms and regression tests. The audit log preserves failures and corrections; the repository includes live-defense exercises and measured limitations.
