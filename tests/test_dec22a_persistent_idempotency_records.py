import pytest
from types import SimpleNamespace
from pyweb.persistent_idempotency_records import *
D="a"*64
def test_identity():assert record_identity("a","x")!=record_identity("b","x")
def test_encode():
    with pytest.raises(ValueError):record_encode("abc",maximum=1)
def test_decode():assert record_decode('{"a":1}')=={"a":1}
def test_replay():assert record_replay(SimpleNamespace(fingerprint=D,response="1"),D)==(1,True)
def test_status():assert record_status(SimpleNamespace(get=lambda *_:None),"a","x")=="missing"
def test_reserve():
    with pytest.raises(RuntimeError):record_reserve(SimpleNamespace(in_transaction=lambda:False),"a","x",D)
def test_complete():
    r=SimpleNamespace(response=None);assert record_complete(SimpleNamespace(flush=lambda:None),r,1)==1
def test_atomic():
    with pytest.raises(ValueError):execute_atomic(None,"a","x",D,None)
def test_authorized():
    with pytest.raises(PermissionError):execute_authorized_atomic(None,"a","x",D,None,actor=None,authorize=lambda *_:True)
def test_lookup():assert record_lookup_replay(SimpleNamespace(get=lambda *_:None),"a","x",D) is None
