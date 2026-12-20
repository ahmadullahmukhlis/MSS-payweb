import pytest
from pyweb import cache_expiry_jitter_adapter as m
class Cache:
    def __init__(self):self.data={}
    def put(self,key,value,ttl):self.data[key]=(value,ttl);return ttl
    def get(self,key,default=None):return self.data.get(key,(default,0))[0]
    def forget(self,key):return self.data.pop(key,None)
def cache():
    return m.JitteredCache(Cache(),spread=5,randbelow=lambda n:n-1)

def test_ttl_bounds():
    assert cache().ttl_bounds(3)==(1,3)

def test_sample_ttl():
    assert cache().sample_ttl(10)==5

def test_with_spread():
    assert cache().with_spread(2).sample_ttl(10)==8

def test_put_sampled():
    c=cache();assert c.put_sampled("x",1,10)==5 and c.get("x")==1

def test_put_many():
    c=cache();assert c.put_many({"a":1,"b":2},10)=={"a":5,"b":5}

def test_put_with_ttls():
    assert cache().put_with_ttls({"a":(1,10),"b":(2,3)})=={"a":5,"b":1}

def test_get_many():
    c=cache();c.put("a",1);assert c.get_many(["a","b"])=={"a":1,"b":None}

def test_forget_many():
    c=cache();c.put("a",1);c.forget_many(["a"]);assert c.get("a") is None

def test_expiry_window():
    assert cache().expiry_window(10,100)==(105,110)

def test_ttl_samples():
    assert cache().ttl_samples(10,2)==(5,5)
