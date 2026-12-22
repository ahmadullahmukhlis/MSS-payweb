from pyweb import database_transaction_retry_classification as m
from sqlalchemy.exc import DBAPIError
from contextlib import contextmanager
from types import SimpleNamespace
import pytest
class E(Exception): sqlstate='40001'
error=DBAPIError('x',{},E())
class DB:
    engine=SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))
    @contextmanager
    def transaction(self): yield object()

def test_retry_policy_document():
    assert m.retry_policy_document()['attempts']==3

def test_retry_policy_validate():
    assert m.retry_policy_validate(m.retry_policy_document())==m.retry_policy_document()

def test_retry_policy_decision():
    assert m.retry_policy_decision(error,'postgresql',m.retry_policy_document(),attempt=1)['retry']

def test_retry_policy_wait_schedule():
    assert len(m.retry_policy_wait_schedule(m.retry_policy_document(maximum_wait=0)))==0

def test_retry_policy_attempt_capacity():
    assert m.retry_policy_attempt_capacity(m.retry_policy_document())==3

def test_retry_policy_report():
    assert m.retry_policy_report(m.retry_policy_document())['effective_attempts']==3

def test_retry_policy_restrict():
    assert m.retry_policy_restrict(m.retry_policy_document(),m.retry_policy_document(attempts=2))['attempts']==2

def test_run_policy_transaction():
    assert _run()[0]==7

def test_retry_observation_report():
    assert m.retry_observation_report(_run()[1])['retries']==1

def test_retry_observed_transaction():
    assert m.retry_observed_transaction(DB(),lambda s:5,m.retry_policy_document())['value']==5

def _run():
    events=[];calls=[]
    def callback(s):
        calls.append(s)
        if len(calls)==1: raise error
        return 7
    return m.run_policy_transaction(DB(),callback,m.retry_policy_document(),sleep=lambda v:None,on_retry=events.append),events
