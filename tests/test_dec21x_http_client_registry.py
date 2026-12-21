import pytest
from pyweb.http_client_registry import *
class Fake:
    def require_names(self,names):
        if any(n!="a" for n in names):raise KeyError("unknown")
        return tuple(names)
    def client(self,name):return 1
    def warm(self,names):return {n:1 for n in names}
def allow(*_):return True
def test_select():assert http_service_selection(Fake(),["a"])==("a",)
def test_policy():assert http_service_policy(Fake(),["a"])=={"a"}
def test_auth():
    with pytest.raises(PermissionError):http_service_authorize(Fake(),["a"],actor=None,authorize=allow)
def test_resolve():assert http_service_resolve(Fake(),"a",actor=1,authorize=allow)==1
def test_warm():assert http_service_warm_authorized(Fake(),["a"],actor=1,authorize=allow)=={"a":1}
def test_contract():
    with pytest.raises(ValueError):http_service_contract(Fake(),{"a":1})
def test_validate():assert http_service_validate(Fake(),{"a":lambda x:x==1})=={"a":True}
def test_require():
    with pytest.raises(RuntimeError):http_service_require(Fake(),{"a":lambda _:False})
def test_scope():
    with http_service_scope({"a":lambda:None}) as r:assert r.has("a")
def test_dependency():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):http_service_dependency(Fake(),"a",allow,lambda:None)(None)
