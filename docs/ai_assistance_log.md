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
