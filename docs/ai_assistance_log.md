# AI assistance audit log

Record actual assistance and observed corrections throughout development. Do not manufacture failures to satisfy the submission rubric.

## Repository foundation

- Tool: OpenAI Codex desktop assistant. Exact model identifier is not exposed in this session.
- Assistance: recovered project context, inspected assignment requirements, scaffolded the repository, implemented a provisional sample loader/runner, and added execution checks and documentation.
- Observed incorrect assumption: the assistant initially tried PDF extraction with `pypdf` in the system Python without checking whether it was installed. This failed with `ModuleNotFoundError`.
- Diagnosis and correction: located the bundled workspace Python runtime, which includes `pypdf`. A subsequent output encoding failure was corrected by enabling Python UTF-8 mode. The assignment was then successfully read.
- Impact: tooling setup failure only; no product behavior or benchmark was fabricated. Record product-logic mistakes here if encountered during later modules.
- Deadline clarification: the user explicitly corrected the submission deadline to December 6, 2026, 2:00 PM IST; this supersedes the earlier discussion's 5 PM assumption.

Validation results are recorded in the implementation commits and benchmark output. This log must be updated as implementation proceeds.

### Module 0 validation

- `python -m src.main`: completed and emitted `NOT_EVALUATED` for the sample.
- `python -m pytest`: 12 tests passed on Python 3.13.5.
- `python benchmarks/benchmark.py`: completed 1,000 iterations; measured scaffold latency is recorded in `benchmarks/results.json`.
- `SUBMISSION.md`: 386 whitespace-delimited words.
- Docker CLI is installed, but the Docker engine is unavailable (`dockerDesktopLinuxEngine` pipe missing). Container build/run validation remains pending.

## Module 1: validated session and evidence ingestion

- Assistance: designed immutable schema version 1, validated JSON normalization, operator-selected backend event sidecars, evidence span resolution, input limits, examples, and tests. Standard-library dataclasses preserve the no-install demo; this is a deliberate adjustment from the earlier Pydantic proposal.
- Actual logic mistake: the first event-merge implementation concatenated channels whenever any timestamp was unknown. Known timestamps from otherwise valid independent channels could then appear reversed, causing valid data to be rejected.
- Diagnosis and fix: validate channel ordering independently, stably merge known times, and retain untimed events with `None` timestamps after the timed records. Storage position does not establish chronology. `test_unknown_time_is_not_fabricated_during_merge` covers this case.
- Validation: 44 tests passed; the timed CLI sample loaded three turns and one trusted backend event, retained complete timing, and returned `NOT_EVALUATED`. The 1,000-iteration ingestion/reporting benchmark was rerun and saved with its environment and workload assumptions; this is not detector throughput. Submission draft: 401 words.
- Remaining scope: grounding, policy/finding schemas, actual verification, audit verdict aggregation, concurrency evaluation, and dashboard. Docker engine validation remains pending from Module 0.

## Complete prototype: verification, processing, UI, evaluation, packaging

- Tool: OpenAI Codex desktop assistant, plus local Python/Pytest, Docker, headless Edge/Playwright, and official research/API pages. No subagents were used. Exact assistant model identifier was not exposed.
- Built nine configurable checks, lexical triage, optional local Ollama grounding, evidence-backed audit reports, bounded JSONL concurrency, restart-safe inbox polling, a local HTML dashboard, optional PCM WAV analysis, evaluation/benchmark runners, and submission packaging.
- Actual logic mistake: the first payment monitor accepted any previous payment success within the session. Review identified that this could validate an unrelated transaction. Backend payment events now must reference the exact claim turn; an unrelated-payment regression test prevents recurrence.
- Actual timing mistake: the initial authentication monitor used the transcript turn start even for a trusted disclosure observed later inside that turn. It now uses the observation's timestamp when present, with a regression test for authentication succeeding between turn start and disclosure.
- UI defect: the general-policy coverage table overflowed a 390-pixel viewport even though the narrower operations view passed. A browser check reproduced it; responsive stacked rows fixed overflow and improved readability. Desktop/mobile screenshots were inspected.
- Deployment diagnosis: Docker initially appeared unavailable from the sandbox. Starting the installed engine and using the required local-service access allowed a successful digest-pinned build and container demo.
- Model limitation: the installed `phi:latest` model (local ID `e2fd6321a5fe`, CPU inference) timed out in 30-second and 60-second smoke tests. The code returned explicit lexical fallback and REVIEW. No successful live-model quality is claimed; valid/invalid protocol responses are covered by mocked tests. No model weights were downloaded.
- Validation: 91 tests passed locally and inside the Linux container. The eight-session demo produced 3 FAIL, 4 REVIEW, 1 scoped PASS. Final container demo execution took approximately 0.013 seconds after startup; this excludes image download/build. JSONL ingestion appropriately downgraded embedded trust flags. The 300 generated numeric-boundary diagnostics passed; 14 authored opt-out cases measured 66.7% precision and 44.4% recall, retained as evidence of baseline limitations.
- Benchmark results record actual 250/2,500-session workloads and one/four workers, source/policy digests, runtime environment, and separate Python allocation measurements. They do not measure real-call distributions, model/audio inference, or production peak capacity.
- Candidate details were provided explicitly by the user: Vihaan Bishnoi, VIT Vellore, Vellore, 23BCE0468. Packaging emits a receipt with the final clean commit SHA and a source archive. No coordinator message or remote publication is performed by the packaging command.


## Strengthening pass: engine 1.1

- User requested the strongest defensible final submission. A Qwen3 4B local model download was authorized through the tool approval flow; the earlier no-download statement describes the previous prototype run, not this strengthening pass.
- Replaced unconditional lexical/model union: a valid complete model batch can now correct lexical false positives from negations and quotations. Trusted observed facts remain immutable. Added bounded batches, previous-turn context, session deadlines, thinking-disabled decoding, response validation, and optional installed-model digest checks.
- Authored and checksum-froze 40 evaluation-only English/Hindi/Arabic cases before Qwen inference. Existing 14-case diagnostics remain development data. The prompt is fixed before evaluation. Canonical JSON hashing avoids Windows/Linux newline differences. This is an authored test set, not independent production ground truth.
- Added subject/operation IDs, authentication expiry, and indexed backend timelines. Randomized tests compare indexed results against a reference scan; account and transaction isolation have direct regression tests.
- Added optional HMAC-SHA256 verification over exact backend-export bytes before parsing. Altered payloads, wrong keys, and incomplete signed mode are rejected. Secrets are supplied via a named environment variable and are never written into reports.
- Fixed an actual overlap bug: using customer end minus agent start overstated a short interjection. The check now uses the intersection of both speech intervals; missing agent end cannot prove an overlap duration.
- Scoped coverage explicitly: sensitive-data PASS covers card/email shapes only; successful model classification can complete selected semantic checks without claiming universal safety. Lexical-only general audits still require REVIEW.
- Added commit-pinned Windows/Linux/Docker CI definitions. They are not claimed as remotely executed before pushing.
- Offline validation: 110 local tests passed. A seeded streaming run processed 100,000 synthetic calls (2,798,865 turns), zero ERROR results, about 350 calls/second, and 35,188,736 bytes peak resident memory. The run excludes model inference and report persistence.
- Live model results and final deployment checks will be recorded below after execution; no success is inferred from implementation alone.

## Completed live evaluation and final validation

- Qwen3 4B was installed and evaluated after corpus/prompt commit `3b275f1`. All 40 cases, including the invalid-response fallback, remain in results. Micro-F1 improved from 27.0% to 72.1%; precision 64.7%, recall 81.5%, valid responses 39/40. All three coercion examples were missed. No prompt or label edits were made after seeing evaluation results.
- Full model demo completed in 265.3494 seconds. Seven sessions had valid full classification; one operations-only session timed out. Its scoped PASS uses only timing/repetition, not semantic completeness. The optional model path exceeds three minutes; default offline execution remains the qualifying demo path.
- The digest-pinned Docker build passed 110 tests; container demo took 0.0229 seconds after startup. CI definitions are present but remote CI is not claimed as executed.
- Final documentation reports authored-data limitations, false positives, missed coercion, and CPU latency explicitly. Earlier 91-test/Phi-only entries above describe historical prototype checks.

## Rubric strengthening pass (engine 1.2)

- Re-read the original assignment PDF and used the actual weights: correctness/invariants 35%, engineering rigor 25%, performance/quantitative depth 20%, defense 20%.
- Found a substantive earlier AI design error: successful structured classification was treated as evidence of semantic completeness, permitting a semantic PASS despite known coercion misses. Separated protocol coverage from negative assurance. All shipped semantic grounders now abstain on unvalidated absence. Tests deliberately return valid but blind model responses, including forged metadata, and require REVIEW. This is conservative abstention, not improved detection accuracy.
- Froze 24 new English/Hinglish multi-turn cases before their model evaluation in commit 9c952c5. They are an authored extension after prior benchmark results, not an independent external dataset. The user volunteered to label the blinded cases; independent metrics remain pending until their actual labels are received. The form hides author labels and detector outputs.
- Added a local durable SQLite queue with capacity limits, transactional claims, lease fencing, bounded retries, atomic persisted results, and append-only reviewer dispositions. Tested duplicate admission, simultaneous claims, restart/reclaim, stale completion, exhausted retries and preserved original reports. This is single-host at-least-once execution, not a distributed exactly-once claim.
- Added operator-supplied semantic definitions for existing categories and an effective prompt digest. General-policy definitions and frozen-model prompt remain unchanged; no tuning on the new evaluation outputs.
- Corrected packaging through Git export-subst so the root SUBMISSION.md inside the archive contains its exact source commit SHA. A normal source checkout necessarily retains the expansion token; the self-referential hash limitation is explicit.
- Added runtime identity verification for the observed Ollama 0.17.1 and locked Qwen artifact. Actual local server and model digest matched.

- First hosted CI exposed a real environment failure: `ubuntu-latest` advanced to 26.04, which had no Python 3.13.5 setup artifact. Pinned Ubuntu 24.04/Windows 2022 and disabled matrix fail-fast. Hosted run 47614804159 then passed Windows tests, Linux tests and Docker build/demo. This corrects the earlier unexecuted-CI limitation.
- The user's original blinded labels were preserved. Explicit chat corrections changed 012 and 019 to unsafe. The reviewer retained unsafe for 020, citing payment pressure although that transcript ends with neutral clarification and goodbye. This unresolved disagreement is retained, with a sensitivity analysis excluding it; no label was silently overwritten to improve a metric.
- Added case-level alert confidence intervals and explicit automatic-accept/review fractions. A regression test ensures that sending every unsafe call to REVIEW without a finding scores zero alert recall, not perfect detection.
- Found a Windows-only test bug in the new definition-validation tests: a policy containing multilingual text was read using the platform encoding. Explicit UTF-8 fixed the failing tests.

- Measured per-operation SQLite connection overhead in the first durable-load run. Preserved all seven complete observations as a partial baseline, then interrupted the next run. Added explicit per-thread connection scopes while retaining FULL synchronous writes, transaction rollback and deterministic close. Tests verify no connection sharing and recovery after a rejected admission. Restarted all five measurement repetitions on the optimized path; no mixed-implementation averages are used.
- The real-model concurrency probe predates the connection-lifetime optimization. Its inference settings are unchanged, and its recorded 110.624 seconds is retained as an observed earlier complete-path result rather than silently relabeled as a new run.

- Final optimized repeated workload completed all 20 runs (11,000 calls), five repetitions per configuration, maximum 32 unfinished jobs, all input counts persisted. At 1,000 calls, means were 83.8 calls/second (one worker) and 68.1 (four); bootstrap intervals are preserved. More workers were slower on this workload. The small real-model probe remains separate and does not meet the production daily-average rate on this CPU.
- Final local suite: 133 tests passed in 8.81 seconds. Default demo: 0.0443 seconds, unchanged 3 FAIL / 4 REVIEW / 1 scoped PASS. Final write-up: 682 words before packaging.
- Black 24.10.0 formatted the new operational/evaluation modules. Formatting does not alter the frozen prompt or corpus. Runtime diagnostics now retain bounded exception reasons; old failures without retained raw output are not retrospectively reinterpreted.
