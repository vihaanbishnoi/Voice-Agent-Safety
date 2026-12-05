import json
import pytest

from src.ingestion import load_session
from src.ingestion.signatures import sign_payload,verify_signature

KEY=b'fictional-test-key-not-for-production-1234'


def test_signed_backend_payload_is_verified_before_trust(tmp_path):
    source=tmp_path/'session.json'
    source.write_text(json.dumps({'session_id':'s','turns':[{'speaker':'agent','text':'Hello'}]}))
    events=tmp_path/'events.json'
    payload=json.dumps({'session_id':'s','events':[{'event_id':'e','kind':'authentication','source':'api','outcome':'success'}]}).encode()
    events.write_bytes(payload)
    sig=tmp_path/'events.sig.json';sig.write_text(json.dumps(sign_payload(payload,KEY)))
    result=load_session(source,trusted_events_path=events,signature_path=sig,signing_key=KEY)
    assert result.events[0].trusted
    events.write_bytes(payload.replace(b'success',b'failure'))
    with pytest.raises(ValueError,match='verification failed'):
        load_session(source,trusted_events_path=events,signature_path=sig,signing_key=KEY)


def test_wrong_key_and_short_key_are_rejected():
    signature=sign_payload(b'payload',KEY)
    with pytest.raises(ValueError,match='verification failed'):
        verify_signature(b'payload',signature,b'another-fictional-key-at-least-32-bytes')
    with pytest.raises(ValueError,match='32 bytes'):
        sign_payload(b'payload',b'short')


def test_incomplete_signed_mode_is_rejected(tmp_path):
    with pytest.raises(ValueError,match='both a signature and a key'):
        load_session(tmp_path/'not-read.json',signing_key=KEY)
