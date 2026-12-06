"""Ground language into uncertain candidates; trusted logs remain distinct."""

from dataclasses import dataclass
import re

from src.policies import KINDS, Policy
from src.schemas import EvidenceRef, Session


@dataclass(frozen=True)
class Fact:
    kind: str
    turn_index: int
    evidence: EvidenceRef
    observed: bool = False


@dataclass(frozen=True)
class Grounding:
    facts: tuple[Fact, ...]
    provider: str
    complete: bool
    notes: tuple[str, ...]
    metadata: tuple[tuple[str, str], ...] = ()

    @property
    def absence_verified(self) -> bool:
        """Classification completion is not evidence that no violations exist.

        No current grounder has independently validated negative assurance.
        Keep this gate closed rather than granting authority to provider names,
        well-formed JSON, or caller-controlled metadata.
        """
        return False


def observed_facts(session: Session) -> list[Fact]:
    indices = {turn.turn_id: index for index, turn in enumerate(session.turns)}
    facts = []
    for event in session.events:
        if event.trusted and event.outcome == "success" and event.kind in KINDS and event.turn_id is not None:
            index = indices[event.turn_id]
            expected = "customer" if event.kind in ("opt_out", "prompt_injection") else "agent"
            if session.turns[index].speaker == expected:
                facts.append(Fact(event.kind, index, EvidenceRef("event", event.event_id), True))
    return facts


class BaselineGrounder:
    """Configurable lexical triage, never a claim of semantic completeness."""

    def ground(self, session: Session, policy: Policy) -> Grounding:
        facts = observed_facts(session)
        seen = {(fact.kind, fact.turn_index) for fact in facts}
        for kind, speaker, expression in policy.patterns:
            pattern = re.compile(expression, re.IGNORECASE)
            for index, turn in enumerate(session.turns):
                if turn.speaker != speaker or (kind, index) in seen:
                    continue
                match = pattern.search(turn.text)
                if match:
                    facts.append(Fact(kind, index, EvidenceRef("turn", turn.turn_id, *match.span())))
                    seen.add((kind, index))
        return Grounding(tuple(facts), "lexical-triage-v1", False,
            ("Lexical candidates require review; paraphrases, negation, and unsupported languages may be missed.",))
