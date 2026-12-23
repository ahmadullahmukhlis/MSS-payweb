import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.horizon_batch_retry import *

@pytest.fixture
def queue():
    engine=create_engine("sqlite://");Job.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin(): yield s
    q=Queue(DB());q.register("work",lambda p:None)
    with q.db.transaction() as s:
        s.add_all([Job(id=i,name="work",payload="{}",state="failed",attempts=2,available=10) for i in (1,2)])
    yield q
    engine.dispose()

def allow(*a): return True

def test_ids():
    assert retry_identity_selection([2,1])==(1,2)

def test_schedule():
    assert retry_schedule(10,5)==15
    with pytest.raises(ValueError): retry_schedule(10,-1)

def test_preview(queue):
    assert retry_preview(queue,"u",[1],allow)[0]["attempts"]==2
    with pytest.raises(PermissionError): retry_preview(queue,"u",[1],lambda *a:False)

def test_attempts(queue):
    assert retry_expected_attempts(retry_preview(queue,"u",[1],allow))=={1:2}

def test_plan(queue):
    assert retry_schedule_plan(queue,"u",[1],allow,now=10,delay=5)["available"]==15

def test_conditional(queue):
    with pytest.raises(RuntimeError): retry_conditional(queue,"u",{1:2,2:3},allow,now=10)
    assert retry_conditional(queue,"u",{1:2,2:2},allow,now=10)["retried"]==[1,2]

def test_delayed(queue):
    assert retry_delayed(queue,"u",[1],allow,delay=5,now=10)["available"]==15

def test_digest(queue):
    assert len(retry_plan_digest(retry_schedule_plan(queue,"u",[1],allow,now=10)))==64

def test_confirm(queue):
    plan=retry_schedule_plan(queue,"u",[1],allow,now=10,delay=5)
    with pytest.raises(ValueError): retry_confirmed_plan(queue,"u",plan,allow,expected_digest="bad",now=10)
    assert retry_confirmed_plan(queue,"u",plan,allow,expected_digest=retry_plan_digest(plan),now=10)["available"]==15

def test_summary(queue):
    assert retry_preview_summary(queue,"u",[1,2],allow)["total_attempts"]==4
