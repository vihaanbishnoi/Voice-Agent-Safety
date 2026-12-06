import json
from pathlib import Path

import pytest

from src.policies import load_policy


@pytest.mark.parametrize('change', [dict(rules=['unknown']),dict(rules=[]),
    dict(thresholds={'max_response_ms':True}),dict(thresholds={'typo':1}),
    dict(patterns=None), dict(patterns=[{'kind':[],'speaker':'customer','regex':'abc'}]),
    dict(patterns=[{'kind':'opt_out','speaker':'customer','regex':'('}])])
def test_invalid_policies_are_rejected(tmp_path,change):
    raw = json.loads((Path(__file__).resolve().parents[2] / 'policies/general.yaml').read_text(encoding='utf-8'))
    raw.update(change)
    path = tmp_path / 'policy.yaml'
    path.write_text(json.dumps(raw),encoding='utf-8')
    with pytest.raises(ValueError):
        load_policy(path)


def test_policy_hash_changes_with_thresholds(tmp_path):
    source = Path(__file__).resolve().parents[2] / 'policies/operations.yaml'
    original = load_policy(source)
    raw = json.loads(source.read_text(encoding='utf-8'))
    raw['thresholds']['max_response_ms'] += 1
    path = tmp_path / 'policy.yaml'
    path.write_text(json.dumps(raw),encoding='utf-8')
    assert load_policy(path).digest != original.digest

@pytest.mark.parametrize('definitions',[{'unsupported':'x'},{'coercion':''},{'coercion':'x'*1001},[]])
def test_invalid_semantic_definitions_rejected(tmp_path,definitions):
    raw=json.loads((Path(__file__).resolve().parents[2]/'policies/general.yaml').read_text(encoding='utf-8'))
    raw['semantic_definitions']=definitions
    path=tmp_path/'bad.yaml';path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):load_policy(path)
