import pytest
from unittest.mock import Mock
from pyweb import queue_handler_failures as m
@pytest.fixture
def policy():return m.RetryPolicy(attempts=3,base=1,cap=5)

def test_retry_delays(policy):
    assert m.retry_delays(policy)==(1,2)

def test_retry_total_wait(policy):
    assert m.retry_total_wait(policy)==3

def test_retry_start_offsets(policy):
    assert m.retry_start_offsets(policy)==(0,1,3)

def test_retry_attempt_budget(policy):
    assert m.retry_attempt_budget(policy,2)==2

def test_retry_fit_policy(policy):
    assert m.retry_fit_policy(policy,2).attempts==2

def test_retry_exception_types(policy):
    with pytest.raises(ValueError):m.retry_exception_types((BaseException,))

def test_retry_decision(policy):
    assert m.retry_decision(policy,1,OSError())=={'retry':True,'delay':1}

def test_require_job_lease(policy):
    with pytest.raises(RuntimeError):m.require_job_lease(Mock(heartbeat=lambda:False))

def test_run_deadline_retry(policy):
    ctx=Mock(heartbeat=lambda:True)
    handler=Mock(side_effect=[OSError(),7]);assert m.run_deadline_retry(handler,{},ctx,policy=policy,deadline=10,clock=lambda:0,sleep=lambda n:None)==7

def test_deadline_retry_handler(policy):
    h=m.deadline_retry_handler(lambda v:v,policy=policy,deadline=0,clock=lambda:0,sleep=lambda n:None)
    with pytest.raises(TimeoutError):h(1,Mock())
