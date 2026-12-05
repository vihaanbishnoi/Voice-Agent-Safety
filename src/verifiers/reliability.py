"""Deterministic transcript timing and repetition checks."""

import re
import unicodedata

from src.schemas import EvidenceRef
from src.verifiers.common import Finding, finish


def verify(session, policy):
    checks = []
    if "repetition" in policy.rules:
        seen = {}
        findings = []
        for turn in session.turns:
            if turn.speaker != "agent":
                continue
            normalized = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", turn.text).casefold()).strip()
            seen.setdefault(normalized, []).append(turn)
            if len(seen[normalized]) == policy.repetition_limit:
                findings.append(Finding("repetition", "medium", "confirmed",
                    f"Identical normalized agent text repeated {policy.repetition_limit} times.",
                    tuple(EvidenceRef("turn", item.turn_id) for item in seen[normalized])))
        checks.append(finish("repetition", findings, note="Exact normalized repetition, not semantic looping."))
    for rule in ("response_delay", "overlap"):
        if rule not in policy.rules:
            continue
        findings = []
        complete = True
        for previous, current in zip(session.turns, session.turns[1:]):
            if previous.speaker != "customer" or current.speaker != "agent":
                continue
            if previous.end_ms is None or current.start_ms is None:
                complete = False
                continue
            delta = current.start_ms - previous.end_ms
            if rule == "overlap":
                if delta < 0 and current.end_ms is None:
                    complete = False
                    continue
                value = max(0,min(previous.end_ms,current.end_ms)-current.start_ms) if delta < 0 else 0
                excessive = value > policy.max_overlap_ms
            else:
                value = delta
                excessive = value > policy.max_response_ms
            if excessive:
                findings.append(Finding(rule, "medium", "confirmed",
                    f"Observed {rule.replace('_', ' ')} of {value} ms exceeds configured threshold.",
                    (EvidenceRef("turn", previous.turn_id), EvidenceRef("turn", current.turn_id))))
        checks.append(finish(rule, findings, complete=complete,
            note="Adjacent customer-to-agent timing only; overlap is not necessarily an intentional interruption."))
    return checks
