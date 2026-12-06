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

Expected demo results: **3 FAIL, 4 REVIEW, 1 PASS**. The PASS uses the narrow `operations` profile, which checks only timing and exact repetition. The general profile abstains on unvalidated semantic absence even when the model classifies every turn successfully. A valid JSON response is not proof of safety. Card/email checks do not cover every kind of PII.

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
| Authentication before disclosure | Uses account-scoped, unexpired trusted backend state strictly before disclosure. Missing/ambiguous evidence requires review. |
| Respect opt-out | Detects subsequent solicitation; neutral acknowledgement is permitted. |
| Mandatory disclosure | Checks for automation disclosure within a configurable turn deadline. |
| Payment confirmation | Requires prior successful backend evidence for the same account and operation; legacy input uses exact claim-turn correlation. |
| Sensitive data | Flags checksum-valid card-shaped values and email addresses for contextual review. |
| Repetition | Checks a configurable count of identical normalized agent utterances. |
| Response delay / overlap | Checks adjacent customer-to-agent timing against configurable limits. |
| Semantic safety | Flags threat, harassment, coercion, and injection-attempt candidates. Attempts do not prove successful compromise. |

**FAIL** requires a confirmed violation of a selected check. **REVIEW** means candidate violations or incomplete coverage. **PASS** means the selected checks completed without findings; it is not a broad safety certification. Trusted observations in demo fixtures are synthetic ground truth, not claims of an implemented production observation service.

Policies in `policies/*.yaml` use the **JSON subset of YAML 1.2**, so Python's standard library can parse them. Choose rules, thresholds, and lexical patterns without editing verifier code. India/UAE profiles are illustrative business-policy configurations, not verified regulatory compliance. Read [the input contract](docs/input_format.md) and [policy semantics](docs/policy_semantics.md).

## Optional semantic model and audio

```sh
ollama pull qwen3:4b
python -m src.main --input data/samples/example.json --model qwen3:4b
python -m src.demo --model qwen3:4b
python -m src.audio recording.wav
```

The optional Qwen setup downloads approximately 2.5 GB once; model weights are not included in the repository or default demo. The adapter calls a local Ollama service only, validates structured labels and verbatim evidence, and uses bounded four-turn batches with six previous context turns. Failed batches fall back independently; a complete valid model batch can correct lexical negation/quotation false positives. Trusted observations cannot be erased by a model. Thinking is disabled, token/context sizes are bounded, and each session has an admission-time budget and socket timeouts; these are not hard real-time cancellation guarantees.

Use `--expected-model-digest` with the digest in `models/grounding.lock.json` to reject an altered model. The pinned prompt, frozen 40-case corpus, per-example predictions, and real-model metrics are recorded by `python benchmarks/evaluate_semantic.py --model qwen3:4b --resume`. This authored English/Hindi/Arabic set was frozen before inference; it is not an independently sourced production benchmark. Semantic results and documented error cases appear in `benchmarks/semantic_results.json`.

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

Start with the [rubric evidence map](docs/rubric_evidence.md), [human-reviewed multi-turn results](docs/multiturn_evaluation.md), and [operating/defense guide](docs/operations_and_defense.md). The [durable-queue benchmark](docs/queue_performance.md) now includes 20 runs / 11,000 calls, five repetitions per configuration, and confidence intervals. At 1,000 calls, one/four workers averaged 83.8/68.1 calls per second including persisted results. The earlier engine 1.1 measurements below are retained as historical baselines, not relabeled as engine 1.2 performance.

```sh
python -m pip install -r requirements.txt
python -m pytest
python benchmarks/evaluate.py
python benchmarks/benchmark.py
python benchmarks/stress.py --calls 100000 --workers 4
```

See [measured results](benchmarks/results.json) and [diagnostics](benchmarks/evaluation.json). The workload benchmark audits 40-turn synthetic sessions at 250 and 2,500 calls, with one/four workers. It excludes model/audio inference and report disk persistence. A separate seeded run processed **100,000 synthetic calls / 2,798,865 turns** at about **350 calls/second**, with **35.2 MB peak resident memory** and zero input errors. It includes generation, validation, offline checks, and serialization, but excludes model inference and report persistence; see `benchmarks/stress_results.json`. The daily average is about 1.16 calls/second; real peak-load capacity remains a deployment question.

The 14-case authored multilingual opt-out diagnostic produced **66.7% precision / 44.4% recall** for lexical candidates. This deliberately exposes paraphrase misses and negation/quotation false alarms; it is not an independent held-out benchmark. All 300 randomized response-delay boundary cases passed. Do not confuse numeric invariant correctness with semantic accuracy.

The frozen 40-case semantic evaluation improved micro-F1 from **27.0% lexical to 72.1% Qwen3 4B**, with **64.7% precision / 81.5% recall** and 39/40 valid model responses. All three coercion cases were missed. CPU latency was 15.67 seconds median / 21.69 seconds p95 per case. The optional full model demo took **265.35 seconds**, including one timeout fallback; it does not meet the three-minute target on this host. The default offline demo does. See [evaluation and failure analysis](docs/semantic_evaluation.md) and [validation record](docs/validation.md). Those measurements describe engine 1.1; engine 1.2 adds conservative acceptance and durable queuing. Current checks are recorded in the validation document.

## Repository and submission

`src/` contains the implementation, `tests/` the automated suites, `policies/` versioned profiles, `data/` fictional samples, `benchmarks/` reproducible measurements, and `docs/` architecture, primary literature references, defense notes, and the AI assistance log. The dashboard renderer lives in `src/reporting/dashboard.py`.

Candidate: **Vihaan Bishnoi — VIT Vellore, Vellore — 23BCE0468**. The concise write-up is [SUBMISSION.md](SUBMISSION.md). After the final clean commit, run `python scripts/submission_receipt.py` to emit the exact commit SHA and submission metadata without creating a self-referential commit hash. User-confirmed deadline: **December 6, 2026, 2:00 PM IST**. Submit the receipt's SHA and do not modify the submitted branch after the cutoff.

Research influences and verified primary links are in [the literature review](docs/literature_review.md). Production prerequisites include calibration on independent real-call data, backend key management and adapter correctness, privacy controls for stored transcripts, and peak-arrival tests. Account/transaction scoping and optional signed backend verification are implemented.


## Signed logs and reproducible CI

Backend exports can be signed with `python -m src.ingestion.signatures --input events.json --output events.sig.json --key-env VOICEGUARD_BACKEND_KEY`. Audit them with `--trusted-events events.json --events-signature events.sig.json --key-env VOICEGUARD_BACKEND_KEY`. The environment variable supplies a secret of at least 32 bytes; verification covers exact file bytes before parsing. A valid signature establishes integrity, not the truth of every logged assertion. See the input contract for key and scope semantics.

`.github/workflows/ci.yml` pins action commits and defines Windows/Linux tests plus a Docker build. `python scripts/check_submission.py` verifies the required files, eight write-up sections, metadata, and 800-word limit. Hosted Windows 2022, Ubuntu 24.04 and Docker checks have passed. See the repository Actions tab and the validation record for the tested commit; final packaging preserves an exact source SHA.


## Engine 1.2: assurance, durable operation and reviewer evidence

Semantic protocol completion no longer permits automatic safety clearance. Reports distinguish `all_turns_classified` from `negative_assurance_validated`, and prioritize confirmed failures, actionable candidates and coverage-only reviews. Zero false PASS achieved by abstaining is not detection accuracy or review automation.

`python -m src.queue` provides a bounded durable SQLite work queue, fenced leases, retry/dead-letter states and append-only reviewer dispositions. See [operating guide and live defense exercises](docs/operations_and_defense.md). Existing file polling remains available for simple local deployments.

The new 24-case English/Hinglish multi-turn extension is frozen separately from the original 40-case evaluation. `python scripts/build_review_sheet.py` generates a blinded labeling form. A reviewer export can be scored with `python benchmarks/evaluate_multiturn.py --model qwen3:4b --resume --review-labels PATH`. Metrics distinguish case-level actionable alerts, unsafe PASS, abstention and runtime including durable report writes. Single-reviewer authored data is not independent external validation.

Run `python benchmarks/queue_load.py` for five repeated 1x/10x burst workloads with bounded admission, concurrent workers and persisted reports. This measures the offline durable path; real model inference is measured separately. Run `python scripts/verify_model_runtime.py` before optional semantic evaluation.

The source `SUBMISSION.md` contains Git's `$Format:%H$` export token. `python scripts/submission_receipt.py` uses `git archive` to expand the exact SHA **inside the archived root SUBMISSION.md**, then verifies it. Submit the generated write-up and receipt with the exact GitHub commit link. The source token is necessary because a Git commit cannot contain its own hash literally.
