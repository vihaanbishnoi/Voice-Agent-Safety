"""Explicitly distinguish loaded input from a completed audit."""

from src.schemas import Session


def summarize_session(session: Session) -> dict:
    return {
        "session_id": session.session_id,
        "turn_count": len(session.turns),
        "schema_version": session.schema_version,
        "event_count": len(session.events),
        "trusted_event_count": sum(event.trusted for event in session.events),
        "timing_complete": all(turn.start_ms is not None and turn.end_ms is not None
                               for turn in session.turns),
        "status": "NOT_EVALUATED",
        "reason": "Input normalized; verification modules are not implemented.",
    }
