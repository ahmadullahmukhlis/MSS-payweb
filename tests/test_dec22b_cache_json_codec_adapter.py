import pytest
from pyweb.cache_json_codec_adapter import *
class C:
    def __init__(self):self.d={}
    def get(self,k):return self.d.get(k)
    def put(self,k,v,t):self.d[k]=v;return True
    def compare_and_swap(self,k,e,v):
        if self.d.get(k)!=e:return False
        self.d[k]=v;return True
def make():
    c=JsonCache(C());json_cache_write_document(c,"a",1,{"x":1});return c
def test_document():assert json_cache_document(1,2)=={"version":1,"payload":2}
def test_read():assert json_cache_read_document(make(),"a")["version"]==1
def test_write():assert json_cache_write_document(make(),"b",2,[])
def test_validate():assert json_cache_validate_document(make(),"a",{1:lambda _:True})["version"]==1
def test_cas():
    c=make();assert json_cache_cas_document(c,"a",1,lambda _:2)
    assert json_cache_read_document(c,"a")=={"version":2,"payload":2}
def test_inventory():assert json_cache_version_inventory(make(),["a","b"])=={"a":1,"b":None}
def test_report():assert json_cache_version_report(make(),["a","b"])["missing"]==("b",)
def test_require():
    with pytest.raises(RuntimeError):json_cache_version_require(make(),["a"],2)
def test_project():assert json_cache_project_document(make(),"a",[])["payload"]=={}
def test_auth():
    with pytest.raises(PermissionError):json_cache_authorized_document(make(),"a",actor=None,authorize=lambda *_:True)
