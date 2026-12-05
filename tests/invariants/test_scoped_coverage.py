from pathlib import Path

from src.grounding.base import Grounding,Fact
from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Session,Turn,EvidenceRef

POLICY=load_policy(Path(__file__).resolve().parents[2]/'policies/general.yaml')


def test_successful_model_grounding_can_pass_selected_fully_evaluated_checks():
    text='Hello, I am an automated assistant.'
    session=Session('clean',(Turn('agent',text,'t',0,1000),))
    class CompleteGrounder:
        def ground(self,session,policy):
            return Grounding((Fact('mandatory_disclosure',0,EvidenceRef('turn','t')),),'test-model',True,())
    report=audit_session(session,POLICY,CompleteGrounder())
    assert report['status']=='PASS'
    assert all(c['status']=='PASS' for c in report['checks'])
    assert 'card/email shapes only' in next(c['note'] for c in report['checks'] if c['rule_id']=='sensitive_data')


def test_lexical_no_findings_still_requires_review():
    report=audit_session(Session('clean',(Turn('agent','Hello, I am an automated assistant.','t',0,1000),)),POLICY)
    assert report['status']=='REVIEW'
    assert not report['grounding']['all_turns_classified']
