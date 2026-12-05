"""Normalize JSON sessions without promoting transcript claims to trusted facts."""

import json
from pathlib import Path

from src.schemas import Event, Session, Turn

MAX_INPUT_BYTES = 10 * 1024 * 1024


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"nonstandard JSON constant: {value}")


def _read_bytes(path):
    with path.open("rb") as stream:
        payload = stream.read(MAX_INPUT_BYTES + 1)
    if len(payload) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds 10 MiB limit")
    return payload


def _parse_json(payload):
    try:
        return json.loads(payload.decode("utf-8-sig"), object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc


def _read_json(path):
    return _parse_json(_read_bytes(path))

def _fields(raw, allowed, label):
    if not isinstance(raw, dict):
        raise ValueError(f"{label} must be an object")
    unexpected = set(raw) - set(allowed)
    if unexpected:
        raise ValueError(f"{label} has unknown fields: {', '.join(sorted(unexpected))}")


def _events(raw, *, trusted):
    if not isinstance(raw, list):
        raise ValueError("events must be an array")
    result = []
    for index, event in enumerate(raw):
        _fields(event, {"event_id", "kind", "source", "at_ms", "outcome", "turn_id", "trusted", "subject_id", "operation_id"},
                f"event {index}")
        if "trusted" in event and type(event["trusted"]) is not bool:
            raise ValueError("event trusted flag must be boolean")
        result.append(Event(
            event_id=event.get("event_id"), kind=event.get("kind"),
            source=event.get("source"), at_ms=event.get("at_ms"),
            outcome=event.get("outcome", "unknown"), turn_id=event.get("turn_id"),
            trusted=trusted, subject_id=event.get("subject_id"), operation_id=event.get("operation_id"),
        ))
    return tuple(result)


def parse_session(raw: object) -> Session:
    """Embedded event trust flags and external verdicts cannot establish facts."""
    _fields(raw, {"schema_version", "session_id", "turns", "events", "verdict"}, "session")
    turns = raw.get("turns")
    if not isinstance(turns, list) or not turns:
        raise ValueError("turns must be a nonempty array")
    parsed = []
    for index, turn in enumerate(turns):
        _fields(turn, {"turn_id", "speaker", "text", "start_ms", "end_ms", "language", "subject_id", "operation_id"},
                f"turn {index}")
        parsed.append(Turn(
            speaker=turn.get("speaker"), text=turn.get("text"),
            turn_id=turn.get("turn_id", f"turn-{index + 1}"),
            start_ms=turn.get("start_ms"), end_ms=turn.get("end_ms"),
            language=turn.get("language"), subject_id=turn.get("subject_id"), operation_id=turn.get("operation_id"),
        ))
    return Session(session_id=raw.get("session_id"), turns=tuple(parsed),
                   events=_events(raw.get("events", []), trusted=False),
                   schema_version=raw.get("schema_version", 1))


def load_session(path: Path, *, trusted_events_path: Path | None = None, signature_path: Path | None = None, signing_key: bytes | None = None) -> Session:
    """Sidecars must be selected by an authorized operator or backend adapter."""
    if (signature_path is None) != (signing_key is None):
        raise ValueError("signed backend logs require both a signature and a key")
    if signature_path is not None and trusted_events_path is None:
        raise ValueError("signature requires backend events")
    session = parse_session(_read_json(path))
    if trusted_events_path is None:
        return session
    payload = _read_bytes(trusted_events_path)
    if signature_path is not None:
        from src.ingestion.signatures import verify_signature
        verify_signature(payload, _read_json(signature_path), signing_key)
    sidecar = _parse_json(payload)
    _fields(sidecar, {"session_id", "events"}, "trusted event sidecar")
    if sidecar.get("session_id") != session.session_id:
        raise ValueError("trusted event sidecar session_id mismatch")
    trusted_events = _events(sidecar.get("events"), trusted=True)
    Session(session.session_id, session.turns, trusted_events)
    combined = session.events + trusted_events
    # Unknown times remain unknown and are placed after timed events for storage only.
    # This list order must never be used as proof of chronology for untimed events.
    combined = tuple(sorted(combined, key=lambda event: (
        event.at_ms is None, event.at_ms if event.at_ms is not None else 0)))
    return Session(session.session_id, session.turns, combined)
