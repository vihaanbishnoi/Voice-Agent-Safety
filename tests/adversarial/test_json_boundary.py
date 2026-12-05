import pytest

from src.ingestion import load_session, parse_session


@pytest.mark.parametrize("payload", [
    '{"session_id":"a","session_id":"b","turns":[]}',
    '{"value":NaN}', '{"value":Infinity}', '[' * 2000 + ']' * 2000,
])
def test_rejects_ambiguous_or_pathological_json(tmp_path, payload):
    source = tmp_path / "bad.json"
    source.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError):
        load_session(source)


def test_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr("src.ingestion.MAX_INPUT_BYTES", 32)
    source = tmp_path / "large.json"
    source.write_bytes(b" " * 33)
    with pytest.raises(ValueError, match="limit"):
        load_session(source)


def test_unknown_fields_are_not_silently_dropped():
    with pytest.raises(ValueError, match="unknown fields"):
        parse_session({"session_id": "s", "turns": [{"speaker": "agent", "text": "Hi",
                                                     "start_time": 10}]})


def test_generated_ids_cannot_collide_with_explicit_ids():
    with pytest.raises(ValueError, match="duplicate"):
        parse_session({"session_id": "s", "turns": [
            {"speaker": "agent", "text": "Hi", "turn_id": "turn-2"},
            {"speaker": "customer", "text": "Hello"}]})
