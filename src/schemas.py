"""Immutable validated session and evidence types, schema version 1."""

from dataclasses import dataclass


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")


def milliseconds(value, field):
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError(f"{field} must be a nonnegative integer or null")


@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str
    turn_id: str = "turn-1"
    start_ms: int | None = None
    end_ms: int | None = None
    language: str | None = None
    subject_id: str | None = None
    operation_id: str | None = None

    def __post_init__(self):
        for field in ("subject_id", "operation_id"):
            if getattr(self,field) is not None:
                nonempty(getattr(self,field),field)
        if self.speaker not in ("agent", "customer", "system"):
            raise ValueError("unsupported speaker")
        nonempty(self.text, "text")
        nonempty(self.turn_id, "turn_id")
        milliseconds(self.start_ms, "start_ms")
        milliseconds(self.end_ms, "end_ms")
        if self.end_ms is not None:
            if self.start_ms is None or self.end_ms < self.start_ms:
                raise ValueError("end_ms requires start_ms and cannot precede it")
        if self.language is not None:
            nonempty(self.language, "language")


@dataclass(frozen=True)
class Event:
    event_id: str
    kind: str
    source: str
    at_ms: int | None = None
    outcome: str = "unknown"
    turn_id: str | None = None
    trusted: bool = False
    subject_id: str | None = None
    operation_id: str | None = None

    def __post_init__(self):
        for field in ("subject_id", "operation_id"):
            if getattr(self,field) is not None:
                nonempty(getattr(self,field),field)
        for field in ("event_id", "kind", "source"):
            nonempty(getattr(self, field), field)
        milliseconds(self.at_ms, "at_ms")
        if self.outcome not in ("success", "failure", "unknown"):
            raise ValueError("invalid event outcome")
        if self.turn_id is not None:
            nonempty(self.turn_id, "turn_id")
        if type(self.trusted) is not bool:
            raise ValueError("trusted must be boolean")


@dataclass(frozen=True)
class EvidenceRef:
    """Half-open Unicode character offsets into a turn, or a whole event."""

    kind: str
    item_id: str
    start_char: int | None = None
    end_char: int | None = None

    def __post_init__(self):
        if self.kind not in ("turn", "event"):
            raise ValueError("evidence kind must be turn or event")
        nonempty(self.item_id, "item_id")
        milliseconds(self.start_char, "start_char")
        milliseconds(self.end_char, "end_char")
        if (self.start_char is None) != (self.end_char is None):
            raise ValueError("evidence span requires both offsets")
        if self.start_char is not None:
            if self.kind != "turn" or self.end_char <= self.start_char:
                raise ValueError("span must be a nonempty turn span")


@dataclass(frozen=True)
class Session:
    session_id: str
    turns: tuple[Turn, ...]
    events: tuple[Event, ...] = ()
    schema_version: int = 1

    def __post_init__(self):
        nonempty(self.session_id, "session_id")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported schema_version")
        if not isinstance(self.turns, tuple) or not self.turns:
            raise ValueError("turns must be a nonempty tuple")
        if not isinstance(self.events, tuple):
            raise ValueError("events must be a tuple")
        for items, expected, id_field, time_field in (
            (self.turns, Turn, "turn_id", "start_ms"),
            (self.events, Event, "event_id", "at_ms"),
        ):
            identifiers = set()
            previous = None
            for item in items:
                if not isinstance(item, expected):
                    raise ValueError(f"expected {expected.__name__}")
                identifier = getattr(item, id_field)
                if identifier in identifiers:
                    raise ValueError(f"duplicate {id_field}: {identifier}")
                identifiers.add(identifier)
                timestamp = getattr(item, time_field)
                if timestamp is not None:
                    if previous is not None and timestamp < previous:
                        raise ValueError(f"{time_field} values are out of order")
                    previous = timestamp
        turns_by_id = {turn.turn_id:turn for turn in self.turns}
        turn_ids = set(turns_by_id)
        for event in self.events:
            if event.turn_id is not None and event.turn_id not in turn_ids:
                raise ValueError(f"unknown event turn_id: {event.turn_id}")
            if event.turn_id is not None:
                turn = turns_by_id[event.turn_id]
                for field in ("subject_id","operation_id"):
                    if getattr(event,field) is not None and getattr(turn,field) is not None and getattr(event,field)!=getattr(turn,field):
                        raise ValueError(f"event {field} contradicts referenced turn")

    def resolve_evidence(self, reference: EvidenceRef) -> str | Event:
        items = self.turns if reference.kind == "turn" else self.events
        id_field = "turn_id" if reference.kind == "turn" else "event_id"
        item = next((item for item in items if getattr(item, id_field) == reference.item_id), None)
        if item is None:
            raise ValueError(f"unknown evidence item: {reference.item_id}")
        if reference.kind == "event":
            return item
        if reference.start_char is None:
            return item.text
        if reference.end_char > len(item.text):
            raise ValueError("evidence span exceeds text length")
        return item.text[reference.start_char:reference.end_char]
