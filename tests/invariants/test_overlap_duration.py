from pathlib import Path

from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Session,Turn

POLICY=load_policy(Path(__file__).resolve().parents[2]/'policies/operations.yaml')


def check(session):
    report=audit_session(session,POLICY)
    return next(c for c in report['checks'] if c['rule_id']=='overlap')


def test_overlap_uses_actual_intersection_not_customer_remaining_time():
    # Customer has 4 seconds remaining, but agent speaks for only 200 ms.
    session=Session('s',(Turn('customer','Long utterance','a',0,5000),
                         Turn('agent','Yes','b',1000,1200)))
    assert check(session)['status']=='PASS'


def test_unknown_agent_end_cannot_prove_overlap_duration():
    session=Session('s',(Turn('customer','Long utterance','a',0,5000),
                         Turn('agent','Yes','b',1000,None)))
    assert check(session)['status']=='REVIEW'


def test_true_overlap_above_threshold_is_confirmed():
    session=Session('s',(Turn('customer','Long utterance','a',0,5000),
                         Turn('agent','Long interruption','b',1000,2500)))
    assert check(session)['status']=='FAIL'
