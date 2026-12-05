import json
from pathlib import Path

from src.pipeline.batch import audit_jsonl
from src.policies import load_policy


def test_concurrency_preserves_order_isolation_and_invalid_record_errors(tmp_path):
    source = tmp_path / 'sessions.jsonl'
    records = [json.dumps({'session_id':str(i),'turns':[{'speaker':'agent','text':'Repeated'}]}) for i in range(75)]
    records.insert(30,'{')
    source.write_text('\n'.join(records),encoding='utf-8')
    policy = load_policy(Path(__file__).resolve().parents[2] / 'policies/operations.yaml')
    sequential = list(audit_jsonl(source,policy,workers=1))
    parallel = list(audit_jsonl(source,policy,workers=4))
    assert sequential == parallel
    assert parallel[30]['status'] == 'ERROR'
    assert [r['session_id'] for r in parallel if r['status'] != 'ERROR'] == [str(i) for i in range(75)]
    assert all(r['status'] == 'PASS' for r in parallel if r['status'] != 'ERROR')
