# VoiceGuard

**Yubi Problem 4 — AI Voice Agent Safety & Invariant Verification**

VoiceGuard audits completed voice-agent conversations against configurable business policies. It separates transcript claims from trusted backend events, applies temporal and deterministic checks, and produces evidence-backed **PASS / REVIEW / FAIL** reports. The project includes a local dashboard, bounded batch processing, a polling service, optional local-model grounding, and WAV signal analysis.

## Run the complete demo

Requires Python 3.13. No package installation, API key, model download, or network access is needed for the default path.

```sh
python -m src.demo
```

Or use `make run`. The demo audits eight fictional calls and writes:

- `output/dashboard.html`: interactive report; open directly in a browser.
- `output/demo_reports.json`: full findings, evidence, policy hashes, and coverage.
- `output/demo_sessions.jsonl`: example batch input. Embedded trust flags are discarded when re-ingested; use operator-selected backend sidecars for trusted evidence.

Expected demo results: **3 FAIL, 4 REVIEW, 1 PASS**. The PASS uses the narrow `operations` profile, which checks only timing and exact repetition. The general profile intentionally stays REVIEW when semantic/privacy coverage is incomplete.

## Container execution

```sh
 docker build -t voiceguard . && docker run --rm voiceguard
```

On Windows PowerShell 5, run those two commands on separate lines. Docker uses an exact Python image digest and pinned test dependencies; the build executes the tests. Preserve generated reports with a bind mount:

```sh
 docker run --rm -v "${PWD}/output:/app/output" voiceguard
```

The offline demo has been tested on Windows Python 3.13.5 and in the Linux container. Fresh image download time depends on the network; the no-install Python command is the primary three-minute execution path.

## Audit your data

Single transcript and trusted backend events:

```sh
python -m src.main --input data/samples/timed_session.json --trusted-events data/samples/trusted_events.json --html output/call.html
```

Batch input, four workers, ordered JSONL output:

```sh
python -m src.main --jsonl --input output/demo_sessions.jsonl --output output/batch_reports.jsonl --workers 4
```

Add `--policy policies/operations.yaml` to limit checks to timing/repetition, or `--fail-on-violation` for exit code 1 on confirmed FAIL. Invalid input exits 2; review findings exit 0 by default. A malformed JSONL record becomes an ERROR result while other records continue. Fatal file errors leave the previous output intact because writes are atomic.

Continuous local auditing (create the inbox directory first, then publish completed JSON files with atomic rename):

```sh
python -m src.service --inbox data/inbox --output output/audits
```

The service scans every two seconds, skips unchanged input/policy combinations across restarts, and reloads changed policies. `--once` performs one scan. An optional `--trusted-directory` points to a separate backend-owned directory containing matching filenames. The service is a single-process local deployment, not a distributed message broker.

## Verification and evidence

| Check | Behavior |
| --- | --- |
| Authentication before disclosure | Uses trusted backend state strictly before the disclosure. Missing/ambiguous evidence requires review. |
| Respect opt-out | Detects subsequent solicitation; neutral acknowledgement is permitted. |
| Mandatory disclosure | Checks for automation disclosure within a configurable turn deadline. |
| Payment confirmation | Requires a prior successful backend event linked to the specific claim turn. |
| Sensitive data | Flags checksum-valid card-shaped values and email addresses for contextual review. |
| Repetition | Checks a configurable count of identical normalized agent utterances. |
| Response delay / overlap | Checks adjacent customer-to-agent timing against configurable limits. |
| Semantic safety | Flags threat, harassment, coercion, and injection-attempt candidates. Attempts do not prove successful compromise. |

**FAIL** requires a confirmed violation of a selected check. **REVIEW** means candidate violations or incomplete coverage. **PASS** means the selected checks completed without findings; it is not a broad safety certification. Trusted observations in demo fixtures are synthetic ground truth, not claims of an implemented production observation service.

Policies in `policies/*.yaml` use the **JSON subset of YAML 1.2**, so Python's standard library can parse them. Choose rules, thresholds, and lexical patterns without editing verifier code. India/UAE profiles are illustrative business-policy configurations, not verified regulatory compliance. Read [the input contract](docs/input_format.md) and [policy semantics](docs/policy_semantics.md).

## Optional semantic model and audio

```sh
python -m src.main --input data/samples/example.json --model YOUR_INSTALLED_MODEL
python -m src.audio recording.wav
```

The model adapter calls a local Ollama service only, requests structured labels and verbatim evidence, validates every turn, and falls back to lexical triage on timeout or malformed output. No model is automatically downloaded. The installed `phi:latest` smoke test timed out on this machine; fallback behavior was verified, but successful live-model quality is **not** claimed. Protocol success and invalid-output behavior are covered by mocked tests. Select and validate an appropriate instruction model before relying on semantic coverage.

Audio analysis accepts uncompressed 16-bit mono/stereo PCM WAV up to 30 minutes. It reports low-energy intervals and clipping. It does not transcribe speech, identify speakers, or infer emotion.

## Architecture

```mermaid
flowchart LR
    A[Transcript JSON / JSONL] --> B[Validated immutable sessions]
    L[Operator-selected backend logs] --> B
    B --> C[Lexical triage / optional local model]
    C --> D[Temporal and semantic checks]
    B --> E[Deterministic and timing checks]
    P[Versioned policies] --> D
    P --> E
    D --> F[Coverage-aware verdict and evidence]
    E --> F
    F --> G[Atomic JSON / local HTML dashboard]
```

Batch queues submit at most twice the worker count; state is isolated by session. Reports preserve source evidence, policy/input SHA-256 hashes, and incomplete coverage. Full implementation decisions and scalability limits are in [architecture](docs/architecture.md).

## Tests and measurements

```sh
python -m pip install -r requirements.txt
python -m pytest
python benchmarks/evaluate.py
python benchmarks/benchmark.py
```

See [measured results](benchmarks/results.json) and [diagnostics](benchmarks/evaluation.json). The workload benchmark audits 40-turn synthetic sessions at 250 and 2,500 calls, with one/four workers. It excludes model/audio inference and report disk persistence. The 100,000-calls/day average is about 1.16 calls/second; peak-load capacity remains a deployment question.

The 14-case authored multilingual opt-out diagnostic produced **66.7% precision / 44.4% recall** for lexical candidates. This deliberately exposes paraphrase misses and negation/quotation false alarms; it is not an independent held-out benchmark. All 300 randomized response-delay boundary cases passed. Do not confuse numeric invariant correctness with semantic accuracy.

## Repository and submission

`src/` contains the implementation, `tests/` the automated suites, `policies/` versioned profiles, `data/` fictional samples, `benchmarks/` reproducible measurements, and `docs/` architecture, primary literature references, defense notes, and the AI assistance log. The dashboard renderer lives in `src/reporting/dashboard.py`.

Candidate: **Vihaan Bishnoi — VIT Vellore, Vellore — 23BCE0468**. The concise write-up is [SUBMISSION.md](SUBMISSION.md). After the final clean commit, run `python scripts/submission_receipt.py` to emit the exact commit SHA and submission metadata without creating a self-referential commit hash. User-confirmed deadline: **December 6, 2026, 2:00 PM IST**. Submit the receipt's SHA and do not modify the submitted branch after the cutoff.

Research influences and verified primary links are in [the literature review](docs/literature_review.md). Production prerequisites include calibrated multilingual grounding, authenticated log adapters, transaction/identity scoping, privacy controls for stored transcripts, representative held-out data, and peak-load tests.
