from dataclasses import replace
from pathlib import Path
import random

import pytest

from src.grounding.base import Grounding
from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Event,Session,Turn
from src.verifiers.timeline import TimelineIndex

POLICY=load_policy(Path(__file__).resolve().parents[2]/'policies/general.yaml')


def findings(session,rule='auth_before_disclosure',policy=POLICY):
    return [f for f in audit_session(session,policy)['findings'] if f['rule_id']==rule]


def test_other_accounts_authentication_cannot_authorize_disclosure():
    turn=Turn('agent','Your balance is 100.','t',1000,2000,subject_id='account-b')
    session=Session('s',(turn,),(
        Event('a','authentication','backend',500,'success',trusted=True,subject_id='account-a'),
        Event('d','financial_disclosure','observer',1000,'success','t',True,subject_id='account-b')))
    assert findings(session)
    authenticated=replace(session,events=(replace(session.events[0],subject_id='account-b'),session.events[1]))
    assert not findings(authenticated)


@pytest.mark.parametrize('age,expected',[(300000,False),(300001,True)])
def test_authentication_expiry_boundary(age,expected):
    turn=Turn('agent','Your balance is 100.','t',age,age+1000)
    session=Session('s',(turn,),(
        Event('a','authentication','backend',0,'success',trusted=True),
        Event('d','financial_disclosure','observer',age,'success','t',True)))
    assert bool(findings(session)) is expected


def test_operation_id_correlates_without_turn_id_but_other_operation_does_not():
    turn=Turn('agent','Your payment was processed.','t',1000,2000,subject_id='a',operation_id='tx-2')
    session=Session('s',(turn,),(
        Event('p','payment','backend',500,'success',trusted=True,subject_id='a',operation_id='tx-2'),
        Event('c','payment_claim','observer',1000,'success','t',True)))
    assert not findings(session,'payment_confirmation')
    unrelated=replace(session,events=(replace(session.events[0],operation_id='tx-1'),session.events[1]))
    assert findings(unrelated,'payment_confirmation')


def test_contradictory_turn_scope_is_rejected():
    with pytest.raises(ValueError,match='subject_id contradicts'):
        Session('s',(Turn('agent','Text','t',subject_id='a'),),(
            Event('e','financial_disclosure','observer',turn_id='t',subject_id='b'),))


def test_index_matches_reference_scan_over_randomized_scoped_timelines():
    rng=random.Random(731)
    events=tuple(Event(str(i),'authentication','backend',rng.randint(0,30)*100,
                       rng.choice(['success','failure','unknown']),trusted=True,subject_id=rng.choice(['a','b']))
                 for i in range(250))
    events=tuple(sorted(events,key=lambda e:e.at_ms))
    session=Session('s',(Turn('agent','Text'),),events)
    index=TimelineIndex(session)
    for _ in range(200):
        cutoff=rng.randint(0,40)*100
        subject=rng.choice(['a','b','c'])
        turn=Turn('agent','Text',subject_id=subject)
        matching=[e for e in events if e.subject_id==subject and e.at_ms<cutoff]
        latest=max((e.at_ms for e in matching),default=None)
        expected=tuple(e for e in matching if e.at_ms==latest)
        state=index.prior('authentication',turn,cutoff,1000)
        assert state.events==expected
        assert state.ambiguous==any(e.subject_id==subject and e.at_ms==cutoff for e in events)
        assert state.expired==bool(expected and cutoff-expected[0].at_ms>1000)
