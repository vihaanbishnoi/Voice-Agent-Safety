# Technical defense notes

## What is formally guaranteed?

The executable rules have deterministic semantics over validated inputs: strict prior timing, no cross-session state, no promotion of transcript trust flags, stable policy/input digests, and no PASS on incomplete selected coverage. They do not prove that natural-language grounding or upstream logs are correct. Explain that boundary before discussing accuracy.

## Why is a missing authentication event REVIEW rather than FAIL?

The log may be incomplete. We can confirm a violation when a trusted observer attests disclosure and an unambiguous trusted authentication failure precedes it. Absence alone is not evidence of failure. A production integration can add a log-completeness contract and stronger closed-world guarantees.

## Why use a lexical baseline?

It provides inspectable, offline triage and a fast deterministic demonstration. Its shortcomings are measured rather than hidden: 14 authored opt-out diagnostics yielded 66.7% precision and 44.4% recall. The earlier Phi experiment timed out; the revised adapter uses bounded Qwen3 4B calls, strict output validation, and a frozen multilingual evaluation set. Refer to the measured semantic results, not the model vendor's benchmarks. Replacing or calibrating the grounder does not change the temporal engine.

## Why can the narrow profile PASS while the general profile remains REVIEW?

PASS is scoped to selected checks. The operations profile can fully evaluate exact repetition and available timing. The general profile requires semantic negative assurance that no shipped grounder can establish. It therefore abstains even on structurally complete model output. Narrow card/email checks have their own explicit scope.

## What breaks at 10x scale?

Session-local CPU work and serialization do not automatically improve with Python threads. Model inference and manual review can dominate cost. Look at measured 250/2,500-session rows, not daily-call arithmetic alone. Partition session IDs, bound queue depth, separate inference workers, and index event/evidence lookups before claiming production capacity.

## How would you extend this in an interview?

Add a versioned policy threshold and a boundary test; use the resulting hash to distinguish reports. For a new workflow invariant, define the trusted event contract and evidence requirements before adding a verifier. Demonstrate subject/operation IDs and authentication expiry to show why another account or transaction cannot satisfy the current prerequisite.

## Demo sequence

1. Run `python -m src.demo` and open `output/dashboard.html`.
2. Compare the failed-auth disclosure FAIL with the missing-payment-proof REVIEW.
3. Inspect the opt-out violation's paired evidence.
4. Show the narrower scope of the operations PASS.
5. Run tests and display the benchmark and diagnostic JSON files.
6. Explain the actual AI-generated merge/timing bugs recorded in the audit log.


## Explain the evidence behind improvements

The lexical baseline remains unchanged on the old diagnostic set. The new model is evaluated on a separate 40-case corpus frozen before inference; all predictions and failures are retained. Present micro/macro F1, language breakdown, exact-match counts, and bootstrap uncertainty together. Do not claim the authored corpus proves production performance.

The 100,000-call workload processes 2.8 million generated turns with bounded pending work; peak process memory is measured, not inferred from asymptotic complexity. Explain that the 350 calls/second result excludes model inference and storage, while semantic latency is reported separately.

Signed logs prevent undetected byte tampering by parties without the secret, but do not prove a backend assertion is true or replace identity/transaction scoping. The engine checks these independently.
