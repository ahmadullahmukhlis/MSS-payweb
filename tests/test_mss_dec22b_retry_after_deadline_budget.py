from pyweb import http_retry_after as m
from datetime import datetime,timedelta,timezone
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)

def test_retry_budget_policy():
    assert m.retry_budget_policy()['maximum_attempts']==5

def test_retry_budget_history():
    assert m.retry_budget_history([1,2],m.retry_budget_policy())==(1,2)

def test_retry_budget_remaining():
    assert m.retry_budget_remaining([1,2],m.retry_budget_policy())=={'attempts':3,'seconds':297}

def test_retry_budget_admit():
    assert m.retry_budget_admit('10',[],m.retry_budget_policy(),now=now)==10

def test_retry_budget_append():
    assert m.retry_budget_append('10',[2],m.retry_budget_policy(),now=now)==(2,10)

def test_retry_budget_deadline():
    assert m.retry_budget_deadline('5',[],m.retry_budget_policy(),now=now,deadline=now+timedelta(seconds=4)) is None

def test_retry_budget_response():
    assert m.retry_budget_response(m.retry_after_unavailable(5),'GET',[],m.retry_budget_policy(),now=now)==5

def test_retry_budget_report():
    assert m.retry_budget_report([1],m.retry_budget_policy())['used_seconds']==1

def test_retry_budget_checkpoint():
    assert m.retry_budget_checkpoint([1],m.retry_budget_policy())['delays']==(1,)

def test_retry_budget_restore():
    assert m.retry_budget_restore(m.retry_budget_checkpoint([1],m.retry_budget_policy()))['delays']==(1,)

