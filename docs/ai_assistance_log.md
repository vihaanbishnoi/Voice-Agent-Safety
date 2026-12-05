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
