import pytest
from pyweb import cache_explicit_negative_lookup as m
class Cache:
    def __init__(self):self.data={};self.ttls={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,t):self.data[k]=v;self.ttls[k]=t
    def forget(self,k):return self.data.pop(k,None)
def adapter():return m.NegativeLookup(Cache())

def test_cached_state():
    assert adapter().cached_state("a")=={"state":"absent"}

def test_is_negative():
    a=adapter();a.lookup("a",lambda:None);assert a.is_negative("a")

def test_is_positive():
    a=adapter();a.lookup("a",lambda:0);assert a.is_positive("a")

def test_remember():
    a=adapter();a.remember("a",None);assert a.cache.ttls["a"]==10

def test_refresh():
    a=adapter();a.remember("a",1);assert a.refresh("a",lambda:2)==2

def test_require_positive():
    with pytest.raises(LookupError):
        adapter().require_positive("a")

def test_lookup_many():
    assert adapter().lookup_many(["a","b"],lambda k:k)=={"a":"a","b":"b"}

def test_invalidate_many():
    a=adapter();a.remember("a",1);a.invalidate_many(["a"]);assert a.cached_state("a")["state"]=="absent"

def test_state_counts():
    a=adapter();a.remember("a",None);assert a.state_counts(["a","b"])=={"negative":1,"absent":1}

def test_with_ttls():
    assert adapter().with_ttls(hit_ttl=100,miss_ttl=2).miss_ttl==2
