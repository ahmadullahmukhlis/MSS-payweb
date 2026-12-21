import pytest
from contextlib import contextmanager
from pyweb import api_batch_operation_validation as b
R=[{"id":"a","action":"create","data":{"x":1}}]
A=["create"]
def test_document(): assert b.operation_document(b.validate_batch(R,A)[0])==R[0]
def test_index(): assert b.operation_index(R,A)["a"].action=="create"
def test_groups(): assert len(b.operation_groups(R,A)["create"])==1
def test_counts(): assert b.operation_counts(R,A)=={"create":1}
def test_select(): assert b.operation_select(R,A,["a"])[0].operation_id=="a"
def test_validate(): assert b.operation_validate_data(R,{"create":lambda d:{"x":2}})[0].data=={"x":2}
def test_authorize():
    with pytest.raises(PermissionError): b.operation_authorize(R,{"create":lambda *a:None},1,lambda *a:False)
def test_execute(): assert b.operation_execute(R,{"create":lambda a,d:d["x"]+a},1,lambda *a:True)==({"id":"a","result":2},)
def test_transaction():
    class DB:
        @contextmanager
        def transaction(self): yield "session"
    assert b.operation_execute_transaction(DB(),R,{"create":lambda s,a,d:s},1,lambda *a:True)==({"id":"a","result":"session"},)
def test_plan(): assert b.operation_plan(R,A)=={"count":1,"ids":("a",),"actions":("create",)}
