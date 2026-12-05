from dataclasses import FrozenInstanceError

import pytest

from src.ingestion import parse_session
from src.schemas import Event, EvidenceRef, Session, Turn


@pytest.mark.parametrize("timestamp", [-1, True, 1.2, "10", float("nan")])
def test_invalid_timestamps(timestamp):
    with pytest.raises(ValueError):
        Turn("agent", "Hello", start_ms=timestamp)


def test_overlapping_turns_are_valid_but_reversed_start_order_is_not():
    first = Turn("agent", "Hello", "a", 10, 50)
    second = Turn("customer", "Stop", "b", 20, 30)
    Session("s", (first, second))
    with pytest.raises(ValueError, match="out of order"):
        Session("s", (second, first))


@pytest.mark.parametrize("start,end", [(None, 10), (20, 10)])
def test_invalid_end_times(start, end):
    with pytest.raises(ValueError):
        Turn("agent", "Hello", start_ms=start, end_ms=end)


def test_duplicate_ids_and_dangling_event_references():
    turn = Turn("agent", "Hello")
    with pytest.raises(ValueError, match="duplicate"):
        Session("s", (turn, turn))
    with pytest.raises(ValueError, match="unknown event turn_id"):
        Session("s", (turn,), (Event("e", "authentication", "backend", turn_id="missing"),))


def test_unicode_evidence_and_immutability():
    session = Session("s", (Turn("customer", "हैलो 👋 مرحبا", "t"),))
    assert session.resolve_evidence(EvidenceRef("turn", "t", 5, 6)) == "👋"
    with pytest.raises(ValueError, match="exceeds"):
        session.resolve_evidence(EvidenceRef("turn", "t", 0, 100))
    with pytest.raises(ValueError, match="unknown evidence"):
        session.resolve_evidence(EvidenceRef("event", "missing"))
    with pytest.raises(FrozenInstanceError):
        session.session_id = "other"


@pytest.mark.parametrize("kwargs", [dict(start_char=0), dict(start_char=1, end_char=1),
    dict(start_char=True, end_char=2), dict(start_char=-1, end_char=2)])
def test_invalid_spans(kwargs):
    with pytest.raises(ValueError):
        EvidenceRef("turn", "t", **kwargs)


def test_missing_timing_and_outcomes_stay_unknown():
    session = parse_session({"session_id": "s", "turns": [{"speaker": "agent", "text": "Hi"}],
        "events": [{"event_id": "e", "kind": "authentication", "source": "transcript"}]})
    assert session.turns[0].turn_id == "turn-1"
    assert session.turns[0].start_ms is None
    assert session.events[0].outcome == "unknown"
    assert session.events[0].at_ms is None


@pytest.mark.parametrize("version", [True, 0, 2, "1"])
def test_rejects_unknown_or_coerced_versions(version):
    with pytest.raises(ValueError):
        Session("s", (Turn("agent", "Hi"),), schema_version=version)
