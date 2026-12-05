import json
from pathlib import Path

import pytest

from src.grounding.ollama import OllamaGrounder, parse_response
from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Session, Turn

POLICY = load_policy(Path(__file__).resolve().parents[2] / 'policies/general.yaml')
SESSION = Session('s',(Turn('customer','Please never contact me again.','t'),))


def response(kind='opt_out', quote='never contact me again.'):
    return {'turns':[{'turn_id':'t','labels':[{'kind':kind,'quote':quote}]}]}


def test_model_quotes_are_evidence_but_not_trusted_backend_facts():
    facts = parse_response(response(),SESSION)
    assert len(facts) == 1
    assert facts[0].observed is False
    assert SESSION.resolve_evidence(facts[0].evidence) == 'never contact me again.'


@pytest.mark.parametrize('raw', [{}, {'turns':[]}, response(quote='invented'), response(kind='threat'),
    {'turns':[{'turn_id':'not-real','labels':[]}]}, {'turns':[{'turn_id':'t','labels':[]},{'turn_id':'t','labels':[]}]}])
def test_invalid_model_output_is_rejected(raw):
    with pytest.raises(ValueError):
        parse_response(raw,SESSION)


def test_model_outage_is_review_not_pass(monkeypatch):
    def unavailable(*args,**kwargs):
        raise OSError('offline')
    monkeypatch.setattr('src.grounding.ollama.urlopen',unavailable)
    report = audit_session(SESSION,POLICY,OllamaGrounder('test'))
    assert report['status'] == 'REVIEW'
    assert report['grounding']['all_turns_classified'] is False


def test_valid_model_response_preserves_baseline_signals(monkeypatch):
    class Reply:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,*args):
            return json.dumps({'done':True,'message':{'content':json.dumps({'turns':[{'turn_id':'t','labels':[]}]})}}).encode()
    monkeypatch.setattr('src.grounding.ollama.urlopen',lambda *a,**k:Reply())
    grounding = OllamaGrounder('test').ground(SESSION,POLICY)
    assert grounding.complete
    assert any(f.kind == 'opt_out' for f in grounding.facts)
