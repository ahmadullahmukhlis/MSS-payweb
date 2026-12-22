from pyweb import cache_transactional_invalidation_plan as m
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest
class Cache:
    def __init__(self): self.calls=[]
    def forget(self,key): self.calls.append(key)
@pytest.fixture
def session():
    engine=create_engine('sqlite://')
    try:
        with Session(engine) as s:
            with s.begin(): yield s
    finally: engine.dispose()

def test_invalidation_plan_keys(session):
    assert m.invalidation_plan_keys(session,m.plan_invalidation(session,['a']))==('a',)

def test_invalidation_merge_plans(session):
    assert m.invalidation_merge_plans(session,m.plan_invalidation(session,['a']),m.plan_invalidation(session,['a','b']))['keys']==('a','b')

def test_invalidation_require_budget(session):
    assert m.invalidation_require_budget(session,m.plan_invalidation(session,['a']),1)==('a',)

def test_invalidation_plan_report(session):
    assert m.invalidation_plan_report(session,m.plan_invalidation(session,['a']))['count']==1

def test_invalidation_observe_plan(session):
    assert hasattr(m.invalidation_observe_plan(session,Cache(),m.plan_invalidation(session,['a'])),'__enter__')

def test_invalidation_validate_report(session):
    assert m.invalidation_validate_report({'committed':True,'completed':['a'],'failed':[]})['completed']==('a',)

def test_invalidation_reconcile(session):
    assert m.invalidation_reconcile({'committed':True,'completed':['a'],'failed':[]},['a'])['committed']

def test_invalidation_retry_report(session):
    assert m.invalidation_retry_report(Cache(),{'committed':True,'completed':[],'failed':['a']})['completed']==('a',)

def test_invalidation_require_complete(session):
    assert m.invalidation_require_complete({'committed':True,'completed':['a'],'failed':[]},['a'])['committed']

def test_invalidation_plan_authorized(session):
    assert m.invalidation_plan_authorized(session,['a'],actor=1,authorize=lambda *v:True)['keys']==('a',)

def test_uncommitted_retry():
    with pytest.raises(RuntimeError): m.invalidation_retry_report(Cache(),{'committed':False,'completed':[],'failed':[]})
