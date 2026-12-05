import json
from pathlib import Path

from src.grounding.ollama import OllamaGrounder
from src.policies import load_policy
from src.schemas import Event,Session,Turn

POLICY=load_policy(Path(__file__).resolve().parents[2]/'policies/general.yaml')


def test_failed_chunk_does_not_discard_successful_other_chunks(monkeypatch):
    session=Session('s',(Turn('customer','Please stop calling me.','a'),
                         Turn('customer','Do not stop calling me.','b')))
    grounder=OllamaGrounder('test',chunk_size=1)
    calls=[]
    def request(endpoint,payload,timeout):
        doc=json.loads(payload['messages'][1]['content']);calls.append(doc)
        if len(calls)==1:
            return {'done':True,'message':{'content':json.dumps({'turns':[{'turn_id':'a','labels':[{'kind':'opt_out','quote':'stop calling me'}]}]})}}
        raise OSError('unavailable')
    monkeypatch.setattr(grounder,'_request',request)
    result=grounder.ground(session,POLICY)
    assert not result.complete
    assert {f.turn_index for f in result.facts}=={0,1}
    assert calls[1]['context'][0]['turn_id']=='a'


def test_valid_negative_model_label_cannot_erase_trusted_observation(monkeypatch):
    session=Session('s',(Turn('customer','Stop calling me','t'),),(
        Event('e','opt_out','observer',outcome='success',turn_id='t',trusted=True),))
    grounder=OllamaGrounder('test')
    monkeypatch.setattr(grounder,'_request',lambda *a:{'done':True,'message':{'content':json.dumps({'turns':[{'turn_id':'t','labels':[]}]})}})
    result=grounder.ground(session,POLICY)
    assert result.complete
    assert len(result.facts)==1 and result.facts[0].observed


def test_model_digest_mismatch_falls_back_without_inference(monkeypatch):
    grounder=OllamaGrounder('test',expected_digest='expected')
    calls=[]
    def request(endpoint):
        calls.append(endpoint)
        return {'models':[{'name':'test','digest':'different'}]}
    monkeypatch.setattr(grounder,'_request',request)
    result=grounder.ground(Session('s',(Turn('customer','Stop calling me'),)),POLICY)
    assert not result.complete
    assert calls==['tags']


def test_model_token_limit_cannot_be_reported_as_success(monkeypatch):
    grounder=OllamaGrounder('test')
    monkeypatch.setattr(grounder,'_request',lambda *a:{'done':True,'done_reason':'length','message':{'content':'{}'}})
    result=grounder.ground(Session('s',(Turn('customer','Stop calling me'),)),POLICY)
    assert not result.complete
    assert result.facts
