import pytest
from contextlib import nullcontext
from pyweb.queue_job_dispatch_contract import *
class Q:
    handlers={"a":lambda:None}
    def dispatch(self,name,payload,session=None):return payload
class S:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
SC={"a":job_dispatch_schema(required=["id"],allowed=["id"],validators={"id":lambda v:type(v) is int})}
R=[{"name":"a","payload":{"id":1}}]
def allow(*a):return True
def test_schema():
    with pytest.raises(ValueError):job_dispatch_schema(required=["x"],allowed=[])
def test_registry():assert job_dispatch_registry(Q(),SC).keys()=={"a"}
def test_validate():
    with pytest.raises(ValueError):job_dispatch_validate({"id":"1"},SC["a"])
def test_prepare():assert job_dispatch_prepare(Q(),SC,"a",{"id":1})==R[0]
def test_plan():assert job_dispatch_plan(Q(),SC,R)==tuple(R)
def test_auth():
    with pytest.raises(PermissionError):job_dispatch_plan_authorize(R,None,allow)
def test_atomic():assert job_dispatch_atomic(Q(),SC,R,session=S(),actor=1,authorize=allow)==({"id":1},)
def test_report():assert job_dispatch_schema_report(Q(),SC)["a"]["validated"]==("id",)
def test_one():assert job_dispatch_one(Q(),SC,"a",{"id":1},actor=1,authorize=allow)=={"id":1}
def test_service():assert job_dispatch_service(Q(),SC,allow)(1,"a",{"id":1})=={"id":1}
