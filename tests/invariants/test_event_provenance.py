import json

import pytest

from src.ingestion import load_session
from src.schemas import EvidenceRef


def write(path, raw):
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def transcript():
    return {"session_id": "s", "turns": [
        {"speaker": "agent", "text": "Your identity has been verified."}],
        "events": [{"event_id": "claimed", "kind": "authentication", "source": "backend",
                    "outcome": "success", "trusted": True, "at_ms": 50}]}


def test_payload_cannot_assert_trust_and_sidecar_preserves_failed_outcome(tmp_path):
    source = write(tmp_path / "input.json", transcript())
    sidecar = write(tmp_path / "events.json", {"session_id": "s", "events": [
        {"event_id": "actual", "kind": "authentication", "source": "auth-service",
         "at_ms": 30, "outcome": "failure"}]})
    session = load_session(source, trusted_events_path=sidecar)
    assert session.resolve_evidence(EvidenceRef("event", "actual")).trusted is True
    assert session.events[0].outcome == "failure"
    assert session.resolve_evidence(EvidenceRef("event", "claimed")).trusted is False


@pytest.mark.parametrize("case", ["wrong_session", "duplicate", "out_of_order"])
def test_rejects_invalid_sidecar(tmp_path, case):
    source = write(tmp_path / "input.json", transcript())
    event = {"event_id": "actual", "kind": "authentication", "source": "auth", "at_ms": 10}
    raw = {"session_id": "s", "events": [event]}
    if case == "wrong_session":
        raw["session_id"] = "another-session"
    elif case == "duplicate":
        event["event_id"] = "claimed"
    else:
        raw["events"].append(dict(event, event_id="earlier", at_ms=5))
    sidecar = write(tmp_path / "events.json", raw)
    with pytest.raises(ValueError):
        load_session(source, trusted_events_path=sidecar)


def test_unknown_time_is_not_fabricated_during_merge(tmp_path):
    raw = transcript()
    raw["events"][0]["at_ms"] = None
    source = write(tmp_path / "input.json", raw)
    sidecar = write(tmp_path / "events.json", {"session_id": "s", "events": [
        {"event_id": "actual", "kind": "authentication", "source": "auth", "at_ms": 10}]})
    session = load_session(source, trusted_events_path=sidecar)
    assert session.events[0].at_ms == 10
    assert session.events[1].at_ms is None
