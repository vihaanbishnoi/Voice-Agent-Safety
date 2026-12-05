# Architecture and implementation plan

## Module 0: repository foundation

Implemented: package layout, provisional JSON input, a runnable sample, basic tests, dependency pins, container recipe, and scaffold benchmark. A successfully loaded session yields `NOT_EVALUATED`, never a safety verdict.

## Module 1: session and evidence ingestion

Implemented immutable versioned sessions, turns, source-attributed events, and evidence references with Unicode spans. JSON validation rejects malformed timing, duplicate identifiers, ambiguous keys, and dangling references. Operator-selected backend event sidecars establish a separate trust channel; embedded claims remain untrusted. See `input_format.md` for the full contract. Findings and policy schemas will be defined alongside their verifier consumers, rather than guessed before implementation.

## Next modules

1. Extend the completed session/evidence contract with policy and finding schemas as verification is implemented.
2. Ground language into structured events with explicit uncertainty. Never accept an agent's authentication or payment-success claim as proof of backend success.
3. Implement versioned deterministic and temporal policies with reproducible monitors, including authentication before disclosure and behavior after opt-out.
4. Add semantic and reliability checks behind explicit capability interfaces; unavailable models must produce incomplete coverage, not a clean bill of health.
5. Aggregate evidence into PASS / REVIEW / FAIL with coverage and uncertainty. Retain violations even if subsequent actions correct the procedure.
6. Process independent sessions with bounded queues and isolated state; measure latency, memory, throughput, and 10× workload behavior.
7. Add a dashboard that exposes evidence, rule versions, coverage, and limitations.

## Evaluation

Use separate development and held-out cases; include adversarial paraphrases, multilingual inputs, missing/out-of-order events, concurrent sessions, and false confirmations. Report detector precision/recall separately from throughput. The current benchmark is only a scaffold measurement.

## Reproducibility limits

Python image and Python dependencies use exact version pins. The Docker base tag is not yet digest-pinned, and the container build must be checked on a working Docker engine before claiming container reproducibility. No large models or network APIs are required for the current demo.
