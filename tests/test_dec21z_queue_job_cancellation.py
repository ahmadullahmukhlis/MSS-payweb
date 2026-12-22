import pytest
from types import SimpleNamespace as N
from contextlib import contextmanager
from pyweb.queue_job_cancellation import *
class DB:
    def __init__(self):self.rows={1:N(state="pending",group_id=None)};self.writes=0
    @contextmanager
    def transaction(self):yield self
    def get(self,model,i):return self.rows.get(i)
    def execute(self,stmt):self.writes+=1;return N(rowcount=1)
def queue():return N(db=DB())
def allow(*a):return True
def test_plan():assert cancellation_plan(queue(),[1],actor=1,authorize=allow)==({"id":1,"eligible":True},)
def test_report():assert cancellation_plan_report([{"id":1,"eligible":False}])["ineligible"]==(1,)
def test_eligible():
    with pytest.raises(CancellationConflict):cancellation_require_eligible([{"id":1,"eligible":False}])
def test_digest():assert len(cancellation_plan_digest([]))==64
def test_atomic():
    q=queue()
    with pytest.raises(PermissionError):cancel_atomic(q,[1,2],actor=1,authorize=allow,confirmed=True)
    assert q.db.writes==0
def test_atomic_report():assert cancel_atomic_report(queue(),[1],actor=1,authorize=allow,confirmed=True)["cancelled"]==(1,)
def test_prepare():assert cancellation_prepare(queue(),[1],actor=1,authorize=allow)["plan"][0]["eligible"]
def test_confirm():
    q=queue()
    with pytest.raises(CancellationConflict):cancellation_confirm_plan(q,[1],actor=1,authorize=allow,expected="0"*64)
    assert q.db.writes==0
def test_limit():
    with pytest.raises(ValueError):cancellation_limit([1,2],1)
def test_service():
    q=queue();digest=cancellation_prepare(q,[1],actor=1,authorize=allow)["digest"]
    assert cancellation_service(q,allow)(1,[1],digest)==(1,)
