from dataclasses import replace
from pathlib import Path
import random

from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Session, Turn


def test_unseen_thresholds_and_call_timings():
    policy = load_policy(Path(__file__).resolve().parents[2] / 'policies/operations.yaml')
    rng = random.Random(8341)
    for index in range(100):
        limit = rng.randint(10,10000)
        gap = rng.choice([limit-1,limit,limit+1])
        session = Session(str(index),(Turn('customer','Question','a',0,100),
            Turn('agent','Answer','b',100+gap,200+gap)))
        report = audit_session(session,replace(policy,max_response_ms=limit))
        check = next(c for c in report['checks'] if c['rule_id']=='response_delay')
        assert check['status'] == ('FAIL' if gap>limit else 'PASS')
