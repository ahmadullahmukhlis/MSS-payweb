import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
from pyweb.queue_job_cancellation import *
class S:
    def get(self,*a):return N(state="pending",group_id=None)
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
    def execute(self,*a):return N(rowcount=1)
class DB:
    def transaction(self):return nullcontext(S())
Q=N(db=DB());O={"actor":1,"authorize":lambda *_:True}
def p():return cancellation_session_preview(S(),[1],**O)
def test_plan():assert cancellation_session_plan(S(),[1],**O)[0]["eligible"]
def test_preview():assert len(p()["digest"])==64
def test_confirm():
    with pytest.raises(CancellationConflict):cancellation_session_confirm(S(),[1],"bad",**O)
def test_apply():assert cancellation_session_apply(S(),[1],p()["digest"],**O)==(1,)
def test_transaction():assert cancellation_transaction_apply(Q,[1],p()["digest"],**O)==(1,)
def test_transaction_preview():assert cancellation_transaction_preview(Q,[1],**O)==p()
def test_changes():assert cancellation_plan_changes(p()["plan"],[])["removed"]==(1,)
def test_require():
    with pytest.raises(CancellationConflict):cancellation_result_require({1:False})
def test_service():assert cancellation_session_service(Q,O["authorize"])(1,[1],p()["digest"])==(1,)
def test_response():assert cancellation_confirmed_response(Q,[1],p()["digest"],**O).headers["cache-control"]=="no-store"
