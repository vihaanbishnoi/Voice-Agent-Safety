# Policy semantics and trusted event contract

Policies are JSON documents stored as `.yaml` (JSON is a YAML 1.2 subset). They include `profile_id`, string `version`, a nonempty list of supported `rules`, optional `patterns`, and positive integer `thresholds`. The loader computes a canonical SHA-256 digest. Regex patterns are trusted operator configuration and must not be accepted from callers.

## Supported checks

| Rule | Relevant inputs | Confirmation / uncertainty |
| --- | --- | --- |
| auth_before_disclosure | `financial_disclosure` observation and `authentication` backend outcomes | Confirmed FAIL requires a trusted observation and unambiguous prior failure; missing proof is REVIEW. |
| payment_confirmation | `payment_claim` and `payment` backend outcomes | Same timing semantics and subject scope; matches operation ID when present, otherwise the exact claim turn. |
| respect_opt_out | `opt_out`, then `solicitation` | Confirmed FAIL requires trusted observations plus strictly separated timing. |
| mandatory_disclosure | `mandatory_disclosure` | Requires disclosure before `disclosure_by_turn` zero-based boundary; counts all turns. Missing disclosure needs REVIEW; valid model-classified or trusted observed disclosure can satisfy this check. |
| sensitive_data | Agent text | Email/card-shape candidates only; no-match PASS is restricted to those shapes. Other PII is outside this rule. |
| repetition | Agent text | Unicode-normalized exact repetitions at `repetition_limit` produce FAIL. Not semantic looping. |
| response_delay | Adjacent customer end / agent start | Difference strictly greater than `max_response_ms` produces FAIL; exact boundary passes. |
| overlap | Adjacent customer end / agent start | Intersection of customer and agent intervals strictly greater than `max_overlap_ms` produces FAIL. Missing agent end cannot confirm the duration. |
| semantic_safety | Threat/harassment/coercion/injection labels | Trusted observed harmful behavior can FAIL; inferred labels and injection attempts need REVIEW. |

Backend event outcomes are `success`, `failure`, or `unknown`. For conversational observation events, `success` means an authorized observer attests that the event occurred; it does not mean the behavior was safe. Supported observed kinds are `financial_disclosure`, `opt_out`, `solicitation`, `mandatory_disclosure`, `payment_claim`, `threat`, `harassment`, `coercion`, `prompt_injection`, and `termination`. Backend kinds used by monitors are `authentication` and `payment`. Other event kinds are preserved but currently ignored by these checks.

Observations must reference a turn with the appropriate speaker. The demo's `demo-observer` events are synthetic ground truth. Production observers must have an independently justified trust relationship; naming a source `backend` or putting `trusted: true` in the transcript provides no authority.

`operations.yaml` selects only repetition/delay/overlap. `general.yaml` selects all nine checks. India/UAE use the same illustrative business policies with distinct identities; they do not encode verified law. Changing a profile never changes the meaning of previously stored policy digests.

A confirmed violation dominates REVIEW in the final result. Lexical-only general coverage remains partial even when no findings exist. Valid full model classification records protocol completion only. Unvalidated semantic absence still requires REVIEW; it cannot produce PASS. Empty findings is not synonymous with PASS. Reports include the scope of each check so reviewers can see what was and was not evaluated.
