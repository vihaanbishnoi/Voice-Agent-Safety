# Technical defense notes

## What is formally guaranteed?

The executable rules have deterministic semantics over validated inputs: strict prior timing, no cross-session state, no promotion of transcript trust flags, stable policy/input digests, and no PASS on incomplete selected coverage. They do not prove that natural-language grounding or upstream logs are correct. Explain that boundary before discussing accuracy.

## Why is a missing authentication event REVIEW rather than FAIL?

The log may be incomplete. We can confirm a violation when a trusted observer attests disclosure and an unambiguous trusted authentication failure precedes it. Absence alone is not evidence of failure. A production integration can add a log-completeness contract and stronger closed-world guarantees.

## Why use a lexical baseline?

It provides inspectable, offline triage and a fast deterministic demonstration. Its shortcomings are measured rather than hidden: 14 authored opt-out diagnostics yielded 66.7% precision and 44.4% recall. A configurable local-model adapter exists, but the installed Phi model timed out. Replacing or calibrating the grounder does not change the temporal engine.

## Why can the narrow profile PASS while the general profile remains REVIEW?

PASS is scoped to selected checks. The operations profile can fully evaluate exact repetition and available timing. The general profile includes incomplete PII and semantic interpretation, so no-findings alone cannot imply broad safety.

## What breaks at 10x scale?

Session-local CPU work and serialization do not automatically improve with Python threads. Model inference and manual review can dominate cost. Look at measured 250/2,500-session rows, not daily-call arithmetic alone. Partition session IDs, bound queue depth, separate inference workers, and index event/evidence lookups before claiming production capacity.

## How would you extend this in an interview?

Add a versioned policy threshold and a boundary test; use the resulting hash to distinguish reports. For a new workflow invariant, define the trusted event contract and evidence requirements before adding a verifier. For multiple accounts/transactions per call, introduce principal and transaction IDs rather than reusing a session-wide success.

## Demo sequence

1. Run `python -m src.demo` and open `output/dashboard.html`.
2. Compare the failed-auth disclosure FAIL with the missing-payment-proof REVIEW.
3. Inspect the opt-out violation's paired evidence.
4. Show the narrower scope of the operations PASS.
5. Run tests and display the benchmark and diagnostic JSON files.
6. Explain the actual AI-generated merge/timing bugs recorded in the audit log.
