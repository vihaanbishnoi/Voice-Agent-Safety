# Input contract: schema version 1

Use `python -m src.main --input data/samples/timed_session.json --trusted-events data/samples/trusted_events.json` for a timed session with a backend event sidecar. The original minimal sample remains supported.

## Session JSON

`session_id` is a nonempty string. `schema_version` defaults to integer 1; other versions are rejected. `turns` is a nonempty array. Optional `events` contains untrusted event records. Unknown keys are rejected to catch schema mistakes, except the legacy `verdict` key, which is discarded and never used.

Each turn contains `speaker` (`agent`, `customer`, `system`) and nonempty `text`. Optional fields are `turn_id`, `start_ms`, `end_ms`, and `language`. Missing IDs become `turn-1`, `turn-2`, etc. All IDs must remain unique, including generated IDs. Text is preserved exactly, including Unicode and whitespace within nonempty text; evidence offsets refer to that original text.

Timestamps are nonnegative integer milliseconds relative to session start. Booleans, strings, floats, and negative values are rejected. Missing timing stays `None`, never zero. An end requires a start and cannot precede it. Known start times must be nondecreasing in supplied turn order. Overlapping turns and equal timestamps are allowed; equal times do not establish strict before/after order. Turns are never reordered.

## Events and trust boundary

Each event has a unique `event_id`, nonempty `kind`, and nonempty `source`. Optional fields: `at_ms`, `outcome` (`success`, `failure`, `unknown`, default `unknown`), and `turn_id` referring to an existing turn. Event kinds are extensible strings; policy-specific semantics belong to verifiers. Within each input channel, known event times must be nondecreasing.

Embedded events are always **untrusted**, even when the document supplies `trusted: true` or names a backend as its source. Agent statements never become trusted backend facts automatically.

A sidecar has `session_id` and `events`. It must match the transcript session. The CLI's `--trusted-events` option is an explicit operator trust decision: it marks those events trusted regardless of payload flags. This is not cryptographic authentication. A future service must obtain sidecars from authenticated backend adapters and must not expose this option to conversation participants. In-process code constructing `Event(trusted=True)` is inside the same trusted application boundary.

Across channels, event IDs must remain unique. Timed events are stably merged by timestamp; untimed events follow them for storage, retaining unknown time. **Storage order is not chronological proof for untimed events or equal timestamps.** A turn reference is attribution, not proof that the event happened before or during that turn.

## Evidence and validation

`EvidenceRef` points to a turn or event ID. Turn references can optionally include a half-open `[start_char, end_char)` span measured in Python Unicode code points, not UTF-8 bytes or grapheme clusters. Spans must be nonempty and in bounds. Event references cannot carry text spans. Resolution rejects missing IDs.

Dataclasses are frozen; sessions contain tuples. Validation also applies to direct construction. We use standard-library dataclasses to keep the no-install execution path; Pydantic can be revisited if API integration warrants another dependency.

Files accept UTF-8 with an optional BOM, reject duplicate JSON keys and nonstandard NaN/Infinity constants, and bound each input read to 10 MiB. Extremely deep JSON is rejected. This is a per-file bound, not a production streaming/concurrency implementation. Audits expose timing/event coverage and return PASS, REVIEW, or FAIL under the selected policy. The legacy `summarize_session` helper remains a non-auditing ingestion summary and returns `NOT_EVALUATED`. See `policy_semantics.md` for supported event kinds and verdict rules.


## Account and transaction scope (engine 1.1)

Turns and events accept optional nonempty `subject_id` and `operation_id`. Authentication is matched only within the same subject. A scoped disclosure cannot use an unscoped or different-account authentication. For payment claims, an operation ID takes precedence; without one, the exact claim-turn reference remains the compatibility fallback. If both an event and its referenced turn declare a subject/operation, contradictions are rejected. Existing unscoped inputs retain single-subject semantics; adapters should supply explicit IDs for multi-account calls.

`auth_ttl_ms` defaults to 300,000 ms and is configurable in policy thresholds. An authentication exactly at the TTL boundary is usable; older success requires review. Strict before/after ordering still rejects tied or unknown timestamps as proof.

## Signed backend exports

The CLI accepts `--events-signature signature.json --key-env VOICEGUARD_BACKEND_KEY` together with `--trusted-events`. The named environment variable supplies a secret of at least 32 bytes. Sign completed exports with `python -m src.ingestion.signatures --input events.json --output events.sig.json --key-env VOICEGUARD_BACKEND_KEY`. Use a randomly generated secret managed outside the repository; sample test keys are intentionally fictional.

HMAC-SHA256 covers the exact event-file bytes. Verification happens before parsing those same bytes, avoiding a verify-then-reread race. Missing keys, malformed signatures, and tampering fail closed. Reports record whether the sidecar was HMAC-verified or merely operator-selected. HMAC establishes integrity and possession of the shared key, not truth of backend assertions, fresh delivery, or public-key nonrepudiation. Session IDs, strict chronology, and receipt fingerprints remain separate controls. The polling service currently supports operator-selected sidecars; signed imports use the CLI/API loader.

## Operator semantic definitions (engine 1.2)

Policies may include a `semantic_definitions` object mapping existing event kinds to nonempty descriptions of at most 1,000 characters each. These operator-controlled definitions override the default model taxonomy in its prompt; the effective prompt digest is recorded. They do not create new event kinds, confer trust, or enable automatic semantic acceptance. The measured general profile has no overrides, so its frozen prompt remains unchanged. A new temporal invariant still requires an explicit verifier implementation and tests.

## Protocol coverage versus safety assurance

`grounding.all_turns_classified` means each target turn received a structurally valid classification. It does not mean the labels are correct. `grounding.negative_assurance_validated` is false for all shipped grounders; semantic absence checks therefore remain REVIEW. `review_priority` separates urgent confirmed failures, actionable candidate findings, coverage-only review, and no required review for a completed narrow deterministic scope.
