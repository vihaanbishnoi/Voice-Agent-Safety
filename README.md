# VoiceGuard

Yubi Problem 4: AI Voice Agent Safety & Invariant Verification.

VoiceGuard will audit voice-agent transcripts and trusted session events for policy violations, with evidence attached to each finding. The target workload is 100,000 calls per day; this is a design target, not a measured capability.

## Current status

Modules 0 and 1 establish the repository layout, exact dependency pins, validated immutable sessions, timestamp and evidence validation, and separate ingestion of operator-selected backend events. Detection, semantic grounding, temporal verification, and the dashboard are not implemented yet. The runner deliberately reports `NOT_EVALUATED`; loading a conversation does not establish that it is safe.

## Run

Requires Python 3.13. The scaffold uses only the standard library and downloads no models.

```sh
python -m src.main
```

This runs the bundled sample and writes `output/demo_report.json`. On systems with Make, `make run` invokes the same command. From a fresh checkout, this command needs no dependency installation. The eventual acceptance target is a complete sample audit in under three minutes; the current command only exercises the scaffold.

```sh
python -m src.main --input data/samples/example.json --output output/demo_report.json
python -m pip install -r requirements.txt
python -m pytest
python benchmarks/benchmark.py
```

Container build and execution (Docker must be running):

```sh
docker build -t voiceguard . && docker run --rm voiceguard
```

The container emits its report to stdout. Use `docker run --rm -v "${PWD}/output:/app/output" voiceguard` to retain its JSON report on hosts supporting this volume syntax.

## Planned architecture

```mermaid
flowchart LR
    A[Transcripts and trusted logs] --> B[Ingestion and normalization]
    B --> C[Semantic grounding]
    C --> D[Deterministic and temporal verification]
    C --> E[Semantic and reliability verification]
    P[Versioned policies] --> D
    P --> E
    D --> F[Evidence and verdict aggregation]
    E --> F
    F --> G[Reports and dashboard]
```

Trusted authentication and transaction logs must take precedence over an agent's verbal claims. Missing evidence must remain explicit. Audio ingestion will be optional.

## Repository

- `src/`: ingestion, grounding, verifiers, audio, pipeline, and reporting modules.
- `policies/`: general and illustrative India/UAE policy profiles.
- `tests/`: unit, invariant, adversarial, and integration checks.
- `data/`: bundled fictional samples and future synthetic evaluation cases.
- `benchmarks/`: benchmark runner and measured output.
- `dashboard/`: reserved for the review interface.
- `docs/`: architecture, research notes, and the AI assistance audit log.
- `SUBMISSION.md`: required eight-section submission draft, capped at 800 words.

## Input and output

Schema version 1 accepts UTF-8 JSON sessions with validated turns, optional millisecond timing, language tags, and source-attributed events. Embedded events remain untrusted; an operator can attach backend events through `--trusted-events`. Reports expose input coverage and `NOT_EVALUATED` status. See [the input contract](docs/input_format.md) for fields, ordering, trust boundaries, limits, and evidence offsets.

```sh
python -m src.main --input data/samples/timed_session.json --trusted-events data/samples/trusted_events.json
```

## Evaluation and limitations

Current tests cover sample execution, malformed input, Unicode evidence, timestamp ordering, duplicate IDs, event provenance, hostile JSON, and the prohibition on emitting a safety verdict before verification. Benchmarks measure **scaffold loading and reporting only**, not detection quality or production capacity. Future evaluation must include held-out multilingual and adversarial conversations, precision/recall, latency percentiles, concurrency isolation, bounded queues, and 10× workload analysis.

Research directions are recorded in [the literature notes](docs/literature_review.md). Model availability, licenses, hardware requirements, and effectiveness have not yet been verified. Jurisdiction profiles are placeholders, not regulatory certifications.

## Submission workflow

Design → Implement → Test → Document → Git commit. Maintain the AI audit log as work happens. Submit the exact frozen commit SHA and candidate details. User-confirmed deadline: **December 6, 2026, 2:00 PM IST**. Do not push changes to the submitted branch after the deadline.
