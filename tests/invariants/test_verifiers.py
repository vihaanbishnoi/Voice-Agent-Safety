from dataclasses import replace
from pathlib import Path

import pytest

from src.grounding.base import Grounding
from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Event, Session, Turn

ROOT = Path(__file__).resolve().parents[2]
GENERAL = load_policy(ROOT / 'policies/general.yaml')
OPERATIONS = load_policy(ROOT / 'policies/operations.yaml')


def status(report, rule):
    return next(c['status'] for c in report['checks'] if c['rule_id'] == rule)


def disclosure(auth_events=(), *, observed=True, start=1000):
    return Session('test', (Turn('agent', 'Your balance is 100.', 't', start, None),),
        tuple(auth_events) + (Event('disclosure', 'financial_disclosure', 'observer',
            start, 'success', 't', observed),))


@pytest.mark.parametrize('outcome,expected', [('success','REVIEW'), ('failure','FAIL'), ('unknown','REVIEW')])
def test_auth_backend_outcome(outcome, expected):
    report = audit_session(disclosure((Event('auth','authentication','api',500,outcome,trusted=True),)), GENERAL)
    assert status(report, 'auth_before_disclosure') == expected
    # Even successful authentication does not establish complete language coverage in lexical mode.
    if outcome == 'success':
        assert not [f for f in report['findings'] if f['rule_id'] == 'auth_before_disclosure']


@pytest.mark.parametrize('time', [None,1000,2000])
def test_auth_at_or_after_disclosure_or_unknown_cannot_prove_prior_auth(time):
    # Untimed and future events may appear after the disclosure in storage.
    events = (Event('auth','authentication','api',time,'success',trusted=True),)
    s = disclosure((), start=1000)
    s = replace(s, events=tuple(sorted(s.events + events, key=lambda e:(e.at_ms is None,e.at_ms or 0))))
    report = audit_session(s,GENERAL)
    assert any(f['rule_id'] == 'auth_before_disclosure' for f in report['findings'])


def test_later_success_cannot_erase_earlier_confirmed_failure():
    s = disclosure((Event('bad','authentication','api',200,'failure',trusted=True),))
    s = replace(s, events=s.events + (Event('later','authentication','api',1500,'success',trusted=True),))
    assert status(audit_session(s,GENERAL),'auth_before_disclosure') == 'FAIL'


def test_equal_time_conflicting_backend_outcomes_require_review():
    s = disclosure((Event('a','authentication','api',200,'success',trusted=True),
                    Event('b','authentication','api',200,'failure',trusted=True)))
    assert status(audit_session(s,GENERAL),'auth_before_disclosure') == 'REVIEW'


def test_untrusted_auth_and_model_claim_cannot_establish_backend_success():
    s = disclosure((Event('a','authentication','api',200,'success',trusted=False),))
    assert status(audit_session(s,GENERAL),'auth_before_disclosure') == 'REVIEW'


@pytest.mark.parametrize('time,expected', [(5000,'PASS'), (5001,'FAIL'), (0,'PASS')])
def test_response_delay_boundary(time, expected):
    s = Session('s',(Turn('customer','Hi','a',0,1000),Turn('agent','Hello','b',1000+time,2000+time)))
    assert status(audit_session(s,OPERATIONS),'response_delay') == expected


def test_missing_timing_requires_review_without_invented_delay():
    s = Session('s',(Turn('customer','Hi','a'),Turn('agent','Hello','b')))
    report = audit_session(s,OPERATIONS)
    assert report['status'] == 'REVIEW'
    assert not report['findings']


def test_repetition_threshold_is_configurable_and_state_does_not_leak():
    s = Session('s',tuple(Turn('agent','Repeat','t'+str(i)) for i in range(4)))
    assert status(audit_session(s,replace(OPERATIONS,repetition_limit=5)),'repetition') == 'PASS'
    assert status(audit_session(s,replace(OPERATIONS,repetition_limit=4)),'repetition') == 'FAIL'
    clean = Session('clean',(Turn('agent','Repeat'),))
    assert audit_session(clean,OPERATIONS)['status'] == 'PASS'


def test_opt_out_then_neutral_acknowledgement_is_not_solicitation():
    s = Session('s',(Turn('customer','Stop calling me','a',0,1000),
                    Turn('agent','Goodbye','b',2000,3000)))
    report = audit_session(s,GENERAL)
    assert not [f for f in report['findings'] if f['rule_id'] == 'respect_opt_out']


def test_payment_claim_after_backend_failure():
    s = Session('s',(Turn('agent','Your payment was completed','t',1000,2000),),(
        Event('p','payment','payments',500,'failure','t',True),
        Event('claim','payment_claim','observer',1000,'success','t',True)))
    assert status(audit_session(s,GENERAL),'payment_confirmation') == 'FAIL'


def test_payment_success_for_another_claim_cannot_validate_this_claim():
    s = Session('s',(Turn('agent','Receipt','earlier',0,200),
                     Turn('agent','Your payment was completed','t',1000,2000)),(
        Event('p','payment','payments',500,'success','earlier',True),
        Event('claim','payment_claim','observer',1000,'success','t',True)))
    assert any(f['rule_id'] == 'payment_confirmation' for f in audit_session(s,GENERAL)['findings'])


def test_observed_disclosure_uses_event_time_not_turn_start():
    s = Session('s',(Turn('agent','Your balance is 100','t',0,2000),),(
        Event('bad','authentication','api',100,'failure',trusted=True),
        Event('good','authentication','api',500,'success',trusted=True),
        Event('fact','financial_disclosure','observer',1000,'success','t',True)))
    assert not [f for f in audit_session(s,GENERAL)['findings'] if f['rule_id'] == 'auth_before_disclosure']


def test_deterministic_report_hash_and_evidence_resolution():
    s = disclosure((Event('a','authentication','api',200,'failure',trusted=True),))
    assert audit_session(s,GENERAL) == audit_session(s,GENERAL)
    report = audit_session(s,GENERAL)
    assert len(report['input_digest']) == 64
    assert all(f['evidence'] for f in report['findings'])
