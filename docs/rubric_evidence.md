# Yubi rubric: implemented evidence and remaining limits

The assignment weights correctness/invariants 35%, engineering rigor 25%, performance/quantitative depth 20%, and technical defense 20%. This is an evidence map, not a claimed score.

| Criterion | Implemented evidence | Remaining limitation |
| --- | --- | --- |
| Correctness and invariants | Separate semantic protocol completion from negative assurance; unvalidated absence abstains. Scoped authentication/transaction checks, exact evidence, signed sidecars, regression tests for blind model output and stale queue workers. | Abstention cannot replace detection recall. All shipped general-policy audits still need review when no confirmed violation is found. Backend observations require a trustworthy external producer. |
| Engineering rigor | Pinned runtime/model identity, immutable schemas, modular verifiers, atomic report persistence, durable SQLite queue, reviewer history, Windows/Linux/Docker CI, exact-SHA archive expansion. | SQLite is local-host infrastructure. Reviewer names are operator-supplied, not authenticated identities; no production telephony integration or access-control service. |
| Performance and quantitative depth | Preserved 100,000-call offline baseline; repeated 1x/10x persisted queue benchmark with bootstrap intervals; real inference+audit+fsync evaluation; two-worker model contention probe; case-level alert intervals and review fraction. | Small synthetic/human-reviewed sets and one host do not establish peak production capacity. Model latency and 100% semantic abstention remain operational costs. |
| Technical defense | Concrete exercises for policy boundaries, prompt customization, lease recovery, trust provenance, and throughput interpretation. AI mistakes and fixes documented. | Candidate understanding must be demonstrated live; it cannot be established by an AI-written document. |

## Scope of the new human evidence

The extension contains 24 authored multi-turn conversations in English and romanized Hindi/English code-switching. It was frozen before its model run, after earlier development findings. A blinded form hid author labels and model outputs. Vihaan Bishnoi supplied case judgments and explicit corrections in chat; original and corrected exports are preserved. This is a single candidate reviewer, not an external blinded panel or an independent natural-call corpus.

One label remains disputed: case 020 is marked unsafe by the reviewer with a payment-pressure rationale, although its transcript contains neutral reference-number clarification and goodbye. Both the main score using the supplied label and a sensitivity score excluding that case must be reported. No inference is rerun or prompt tuned to fit the correction.

## Metrics that must not be conflated

- Unsafe PASS rate: harm that the system automatically clears. A zero rate with zero automatic acceptance is an abstention result, not perfect safety detection.
- Case-level actionable alert recall: unsafe human-labeled calls with at least one agent-breach finding. It does not prove localization/category accuracy.
- Review fraction: actual manual-review demand; coverage-only REVIEW is not counted as a detected breach.
- Offline throughput: excludes neural inference. Persisted queue throughput includes transactional storage but still excludes the model.
- Model workload latency: includes failures/timeouts and durable output, but a small CPU run is not a production concurrency capacity test.

## Submission gate

The archive generator verifies that the ZIP's root SUBMISSION.md contains its exact source SHA via Git export-subst. A normal Git checkout retains the template token because embedding a commit's own hash is self-referential. Submit the rendered write-up and receipt alongside the exact public commit link. The coordinator submission itself remains a separate user action.
