"""Stateless per-session audits with policy provenance and explicit coverage."""

from dataclasses import asdict
from hashlib import sha256
import json

from src.grounding.base import BaselineGrounder, Grounding
from src.verifiers import deterministic, reliability, semantic, temporal
from src.verifiers.common import serialize_finding

ENGINE_VERSION = "1.2.0"


def audit_session(session, policy, grounder=None):
    grounder = grounder or BaselineGrounder()
    semantic_rules = {"auth_before_disclosure", "payment_confirmation", "respect_opt_out",
                      "mandatory_disclosure", "semantic_safety"}
    grounding = (grounder.ground(session, policy) if semantic_rules.intersection(policy.rules) else
                 Grounding((), "not-required", True, ("Selected checks do not require semantic grounding.",)))
    checks = (temporal.verify(session, policy, grounding) + deterministic.verify(session, policy)
              + reliability.verify(session, policy) + semantic.verify(session, policy, grounding))
    by_rule = {check.rule_id: check for check in checks}
    if set(by_rule) != set(policy.rules):
        raise ValueError("configured rule did not execute")
    checks = [by_rule[rule] for rule in policy.rules]
    status = "FAIL" if any(check.status == "FAIL" for check in checks) else (
        "REVIEW" if any(check.status == "REVIEW" for check in checks) else "PASS")
    digest = sha256(json.dumps(asdict(session), sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {
        "report_version": 1, "engine_version": ENGINE_VERSION, "session_id": session.session_id, "status": status,
        "scope": "Selected policy checks only; PASS is not a general safety certification.",
        "review_priority": "urgent" if status == "FAIL" else (
            "actionable" if any(c.findings for c in checks) else (
                "coverage-only" if status == "REVIEW" else "none")),
        "input_digest": digest, "policy": {"profile_id": policy.profile_id, "version": policy.version,
                                             "digest": policy.digest},
        "turn_count": len(session.turns), "event_count": len(session.events),
        "trusted_event_count": sum(event.trusted for event in session.events),
        "timing_complete": all(t.start_ms is not None and t.end_ms is not None for t in session.turns),
        "grounding": {"provider": grounding.provider, "all_turns_classified": grounding.complete,
                      "negative_assurance_validated": grounding.absence_verified,
                      "notes": list(grounding.notes), "metadata": dict(grounding.metadata)},
        "checks": [{"rule_id": c.rule_id, "status": c.status, "note": c.note} for c in checks],
        "findings": [serialize_finding(f, session) for c in checks for f in c.findings],
        "transcript": [asdict(turn) for turn in session.turns],
    }
