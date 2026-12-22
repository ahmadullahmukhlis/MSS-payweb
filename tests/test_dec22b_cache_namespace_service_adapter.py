import pytest
from pyweb.cache_namespace_service_adapter import *
class C:
    def __init__(self):self.d={}
    def get(self,k,d=None):return self.d.get(k,d)
    def put(self,k,v,t):self.d[k]=v;return True
def make():return NamespacedCache(C(),"a")
R={"x":lambda v:type(v) is int}
def test_contract():assert namespace_contract(make(),R)==R
def test_validate():
    with pytest.raises(ValueError):namespace_validate(make(),R,"x","bad")
def test_put():assert namespace_checked_put(make(),R,"x",1)
def test_get():assert namespace_checked_get(make(),R,"x",2)==2
def test_many():assert namespace_checked_many(make(),R,{"x":1})=={"x":True}
def test_remember():assert namespace_checked_remember(make(),R,"x",lambda:3)==3
def test_report():assert namespace_contract_report(make(),R)=={"x":"missing"}
def test_require():
    with pytest.raises(RuntimeError):namespace_contract_require(make(),R)
def test_auth():
    with pytest.raises(PermissionError):namespace_authorized_get(make(),R,"x",actor=None,authorize=lambda *_:True)
def test_dependency():assert callable(namespace_checked_dependency(make(),R,"x",lambda *_:True,lambda:1))
