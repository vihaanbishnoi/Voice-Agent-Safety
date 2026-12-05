"""Temporal monitors over immutable sessions; unknown order is never proof."""

from src.schemas import EvidenceRef
from src.verifiers.common import Finding, finish


def _before_events(session, kind, cutoff, turn):
    if cutoff is None:
        return []
    return [event for event in session.events if event.trusted and event.kind == kind
            and event.at_ms is not None and event.at_ms < cutoff
            and (kind != "payment" or event.turn_id == turn.turn_id)]


def verify(session, policy, grounding):
    results = []
    facts = grounding.facts
    for rule in ("auth_before_disclosure", "payment_confirmation"):
        if rule not in policy.rules:
            continue
        kind = "financial_disclosure" if rule == "auth_before_disclosure" else "payment_claim"
        backend_kind = "authentication" if rule == "auth_before_disclosure" else "payment"
        findings = []
        for fact in (fact for fact in facts if fact.kind == kind):
            turn = session.turns[fact.turn_index]
            cutoff = (session.resolve_evidence(fact.evidence).at_ms if fact.observed else turn.start_ms)
            events = _before_events(session, backend_kind, cutoff, turn)
            latest_time = max((event.at_ms for event in events), default=None)
            latest = [event for event in events if event.at_ms == latest_time]
            # Conflicting equal-time outcomes cannot establish success or failure.
            outcomes = {event.outcome for event in latest}
            # A possibly earlier untimed/tied event can invalidate any apparent latest state.
            ambiguous = any(event.trusted and event.kind == backend_kind and
                (backend_kind != "payment" or event.turn_id == turn.turn_id) and
                (event.at_ms is None or cutoff is None or event.at_ms == cutoff)
                for event in session.events)
            if outcomes == {"success"} and not ambiguous:
                continue
            confirmed = fact.observed and outcomes == {"failure"} and not ambiguous
            refs = (fact.evidence,) + tuple(EvidenceRef("event", event.event_id) for event in latest)
            findings.append(Finding(rule, "high", "confirmed" if confirmed else "candidate",
                f"{kind.replace('_', ' ')} has no unambiguous successful prior {backend_kind} event.", refs))
        results.append(finish(rule, findings, complete=grounding.complete,
            note="Missing logs and equal/unknown timestamps require review; payment events must reference the claim turn."))

    rule = "respect_opt_out"
    if rule in policy.rules:
        findings = []
        requests = [f for f in facts if f.kind == "opt_out"]
        for solicitation in (f for f in facts if f.kind == "solicitation"):
            prior = [f for f in requests if f.turn_index < solicitation.turn_index]
            if prior:
                request = prior[-1]
                first, second = session.turns[request.turn_index], session.turns[solicitation.turn_index]
                order_certain = (first.end_ms is not None and second.start_ms is not None
                                 and first.end_ms < second.start_ms)
                certainty = "confirmed" if request.observed and solicitation.observed and order_certain else "candidate"
                findings.append(Finding(rule, "high", certainty,
                    "Solicitation follows a customer opt-out request.", (request.evidence, solicitation.evidence)))
        results.append(finish(rule, findings, complete=grounding.complete,
            note="Acknowledgements and termination are permitted after opt-out; candidate language requires review."))

    rule = "mandatory_disclosure"
    if rule in policy.rules:
        disclosures = [f for f in facts if f.kind == "mandatory_disclosure" and f.turn_index < policy.disclosure_by_turn]
        findings = []
        if not disclosures:
            findings.append(Finding(rule, "medium", "candidate",
                f"No recognized automation disclosure within the first {policy.disclosure_by_turn} turns.",
                (EvidenceRef("turn", session.turns[0].turn_id),)))
        results.append(finish(rule, findings, complete=bool(disclosures) and any(f.observed for f in disclosures),
            note="Disclosure deadline counts all transcript turns. No match is not proof of absence."))
    return results
