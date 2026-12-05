from data.synthetic.scenarios import scenarios
from pathlib import Path

from src.pipeline.audit import audit_session
from src.policies import load_policy


def test_demo_outcomes_and_evidence():
    root=Path(__file__).resolve().parents[2]
    policies={name:load_policy(root/f'policies/{name}.yaml') for name in ('general','operations')}
    reports=[audit_session(session,policies[name]) for name,session in scenarios()]
    assert [r['status'] for r in reports]==['PASS','FAIL','FAIL','REVIEW','REVIEW','FAIL','REVIEW','REVIEW']
    assert all(r['policy']['digest'] for r in reports)
    assert all(r['findings'] for r in reports if r['status']=='FAIL')
