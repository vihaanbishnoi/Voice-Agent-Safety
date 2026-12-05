from dataclasses import replace
import json
from pathlib import Path

from src.policies import load_policy
from src.service import poll_once


def test_polling_is_restart_safe_and_reprocesses_changed_content_and_policy(tmp_path):
    inbox,output = tmp_path/'inbox',tmp_path/'reports'
    inbox.mkdir()
    source = inbox/'call.json'
    raw = {'session_id':'one','turns':[{'speaker':'agent','text':'Hello'}]}
    source.write_text(json.dumps(raw),encoding='utf-8')
    policy = load_policy(Path(__file__).resolve().parents[2]/'policies/operations.yaml')
    assert len(poll_once(inbox,output,policy)) == 1
    assert poll_once(inbox,output,policy) == []
    raw['session_id']='two'
    source.write_text(json.dumps(raw),encoding='utf-8')
    assert len(poll_once(inbox,output,policy)) == 1
    assert len(poll_once(inbox,output,replace(policy,digest='new-version'))) == 1


def test_polling_records_bad_input_then_recovers(tmp_path):
    inbox,output = tmp_path/'inbox',tmp_path/'reports'
    inbox.mkdir()
    source = inbox/'call.json'
    source.write_text('{',encoding='utf-8')
    policy = load_policy(Path(__file__).resolve().parents[2]/'policies/operations.yaml')
    assert poll_once(inbox,output,policy)[0]['status']=='ERROR'
    source.write_text(json.dumps({'session_id':'fixed','turns':[{'speaker':'agent','text':'Hello'}]}),encoding='utf-8')
    assert poll_once(inbox,output,policy)[0]['status']=='PASS'


def test_corrupted_result_and_engine_upgrade_are_reprocessed(tmp_path,monkeypatch):
    inbox,output=tmp_path/'inbox',tmp_path/'reports'
    inbox.mkdir()
    (inbox/'call.json').write_text(json.dumps({'session_id':'s','turns':[{'speaker':'agent','text':'Hi'}]}),encoding='utf-8')
    policy=load_policy(Path(__file__).resolve().parents[2]/'policies/operations.yaml')
    poll_once(inbox,output,policy)
    (output/'call.audit.json').write_text('[]',encoding='utf-8')
    assert len(poll_once(inbox,output,policy))==1
    monkeypatch.setattr('src.service.ENGINE_VERSION','next')
    assert len(poll_once(inbox,output,policy))==1
