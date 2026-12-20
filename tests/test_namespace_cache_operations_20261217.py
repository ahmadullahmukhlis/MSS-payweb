import pytest
from pyweb import cache_namespace_service_adapter as m
class Cache:
    def __init__(self): self.data={}
    def get(self,k,d=None): return self.data.get(k,d)
    def put(self,k,v,t): self.data[k]=v
    def forget(self,k): return self.data.pop(k,None)
def adapter(): return m.NamespacedCache(Cache(),"test")

def test_keys():
    assert list(adapter().keys(["a","b"]))==["a","b"]

def test_contains():
    a=adapter();a.put("a",None);assert a.contains("a")

def test_get_many():
    assert adapter().get_many(["a"],3)=={"a":3}

def test_cached_many():
    a=adapter();a.put("a",None);assert a.cached_many(["a","b"])=={"a":None}

def test_put_many():
    a=adapter();a.put_many({"a":1});assert a.get("a")==1

def test_forget_many():
    a=adapter();a.put("a",1);a.forget_many(["a"]);assert not a.contains("a")

def test_require():
    with pytest.raises(LookupError): adapter().require("a")

def test_remember():
    a=adapter();assert a.remember("a",lambda:1)==a.remember("a",lambda:2)==1

def test_with_namespace():
    a=adapter();a.put("a",1);assert a.with_namespace("other").get("a") is None

def test_lookup_report():
    assert adapter().lookup_report(["a"])["missing"]==("a",)
