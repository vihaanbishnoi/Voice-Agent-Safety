# Problem 4 — AI Voice Agent Safety & Invariant Verification

Candidate Name: **TO BE PROVIDED**

Institution & Roll Identifier: **TO BE PROVIDED**

GitHub Repository: https://github.com/vihaanbishnoi/Voice-Agent-Safety

Target Commit Hash: **TO BE FROZEN AT SUBMISSION**

**Draft: Modules 0 and 1 only. This is not a completed submission.**

## 1. Problem Definition

Continuously audit autonomous voice agents for policy violations and safety breaches, with a target workload of 100,000 daily calls. Findings must be explainable and backed by evidence.

## 2. Solution Approach with Use Case

An operator supplies transcripts and trusted session logs. The planned system normalizes them, grounds conversational events, applies configurable verification rules, and presents evidence-backed findings. A key use case is detecting financial disclosure before verified authentication. Audio processing is optional to keep the default execution lightweight.

## 3. User Interface Design

The current CLI loads a bundled fictional session and emits a JSON scaffold report. A planned dashboard will show violations, evidence, policy versions, and coverage.

## 4. System Architecture & Technical Approach

Python modules separate ingestion, grounding, deterministic/temporal/semantic/reliability verification, pipeline orchestration, and reporting. YAML policy profiles are reserved. The foundation includes immutable validated sessions, timestamps, evidence spans, and operator-selected backend event sidecars; verification is not implemented. The default runner requires no downloaded model.

## 5. Invariants, Concurrency & Edge Conditions

Current checks reject malformed input, duplicate IDs, and invalid evidence spans; embedded event flags cannot assert trust. Unevaluated sessions receive no safety verdict. Planned invariants include authentication before disclosure, isolated per-session state, immutable evidence, and explicit uncertainty for missing trusted events. Concurrency and substantive policy tests remain pending.

## 6. Empirical Benchmarks & Performance Metrics

The benchmark records actual scaffold loading/reporting latency and runtime environment in `benchmarks/results.json`. It does not measure audit accuracy or production throughput. Detector precision/recall, latency under load, and full end-to-end execution remain to be measured.

## 7. Trade-Off Analysis & Scalability Limits

Deterministic temporal checks offer reproducibility, but depend on accurate event grounding. Semantic models may improve coverage at additional cost and latency. Bounded worker queues and independent session processing are planned. Exact bottlenecks at 10× workload have not yet been measured.

## 8. AI Assistance Audit Log

OpenAI Codex assisted with scaffolding, documentation, and checks. An incorrect assumption that system Python included `pypdf` caused extraction to fail; locating the bundled runtime and enabling UTF-8 corrected it. The ongoing audit is maintained in `docs/ai_assistance_log.md`. Exact model identity is not exposed in the session.
