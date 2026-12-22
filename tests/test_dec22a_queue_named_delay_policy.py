import pytest
from datetime import datetime,timezone,timedelta
from contextlib import nullcontext
from pyweb.queue_named_delay_policy import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
class Admission:
    def delay_bounds(self,name):return 0,60
    def dispatch(self,actor,name,payload,*,delay,session):return delay
class Session:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
class DB:
    def transaction(self):return nullcontext(Session())
E=[scheduled_job_entry("a",{},T+timedelta(seconds=10))]
def plan():return scheduled_job_plan(Admission(),E,now=T)
def test_entry():
    with pytest.raises(ValueError):scheduled_job_entry("a",{},datetime(2026,1,1))
def test_plan():assert plan()[0]["delay"]==10
def test_bytes():assert scheduled_plan_bytes(plan())==2
def test_budget():
    with pytest.raises(ValueError):scheduled_plan_budget(plan(),1)
def test_report():assert scheduled_plan_report(plan())["handlers"]=={"a":1}
def test_batch():assert scheduled_batch_dispatch(Admission(),1,E,session=Session(),now=T)==(10,)
def test_transaction():assert scheduled_batch_transaction(DB(),Admission(),1,E,now=T)==(10,)
def test_auth():
    with pytest.raises(PermissionError):scheduled_plan_authorize(plan(),1,lambda *_:False)
def test_authorized():assert scheduled_authorized_batch(Admission(),1,E,session=Session(),now=T,authorize=lambda *_:True)==(10,)
def test_fingerprint():assert len(scheduled_plan_fingerprint(plan()))==64
