import pytest
from pyweb import cache_versioned_payload_adapter as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
def cache():return m.VersionedPayloadCache(Cache(),2)

def test_pack():
    assert cache().pack(1)=={"schema":2,"data":1}

def test_payload_version():
    c=cache();c.put("a",1);assert c.payload_version("a")==2

def test_contains():
    c=cache();c.put("a",None);assert c.contains("a")

def test_with_version():
    assert cache().with_version(3).version==3

def test_get_many():
    c=cache();c.put("a",1);assert c.get_many(["a","b"])=={"a":1,"b":None}

def test_put_many():
    c=cache();c.put_many({"a":1,"b":2});assert c.get("b")==2

def test_forget_many():
    c=cache();c.put("a",1);c.forget_many(["a"]);assert not c.contains("a")

def test_versions():
    c=cache();c.with_version(1).put("a",1);assert c.versions(["a","b"])=={"a":1,"b":None}

def test_stale_keys():
    c=cache();c.with_version(1).put("a",1);assert c.stale_keys(["a"])==("a",)

def test_migrate():
    c=cache();c.with_version(1).put("a",1);assert c.migrate("a",1,lambda v:v+1) and c.get("a")==2
