import pytest
from pyweb.retry_policy import RetryPolicy
@pytest.fixture
def p():return RetryPolicy(attempts=4,initial=1,maximum=3)

def test_minimum_delay(p):
    assert p.minimum_delay()==1

def test_maximum_delay(p):
    assert p.maximum_delay()==3

def test_mean_delay(p):
    assert p.mean_delay()==2

def test_budget_report(p):
    assert p.budget_report(4)['attempts']==3

def test_remaining_schedule(p):
    assert p.remaining_schedule(2)==(2,3)

def test_delay_range(p):
    assert p.delay_range(2)==(0,2)

def test_attempt_at_offset(p):
    assert p.attempt_at_offset(2)==2

def test_deadline_schedule(p):
    assert p.deadline_schedule(10,13)==(10,11,13)

def test_with_execution_limit(p):
    assert p.with_execution_limit(5,1).attempts==2

def test_as_dict(p):
    assert p.as_dict()['schedule']==(1,2,3)
