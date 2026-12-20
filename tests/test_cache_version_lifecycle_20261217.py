import pytest
from pyweb import cache_versioned_keys as m
class Cache:
    def __init__(self):self.data={}
    def get(self,key,default=None):return self.data.get(key,default)
    def put(self,key,value,ttl):self.data[key]=value
    def forget(self,key):return self.data.pop(key,None)

def cache():
    return m.VersionedCache(Cache(),"example","v1")

def test_with_version():
    c=cache();assert c.with_version("v2").key("x")!=c.key("x")

def test_with_namespace():
    c=cache();assert c.with_namespace("other").key("x")!=c.key("x")

def test_keys():
    assert set(cache().keys(["a","b"]))=={"a","b"}

def test_get_many():
    c=cache();c.put("a",1);assert c.get_many(["a","b"])=={"a":1,"b":None}

def test_put_many():
    c=cache();c.put_many({"a":1,"b":2});assert c.get("b")==2

def test_forget_many():
    c=cache();c.put("a",1);c.forget_many(["a"]);assert c.get("a") is None

def test_contains():
    c=cache();c.put("a",None);assert c.contains("a")

def test_missing():
    c=cache();c.put("a",None);assert c.missing(["a","b"])==("b",)

def test_get_previous():
    c=cache();c.with_version("old").put("a",1);assert c.get_previous("a","old")==1

def test_promote_previous():
    c=cache();c.with_version("old").put("a",1);assert c.promote_previous("a","old") and c.get("a")==1
