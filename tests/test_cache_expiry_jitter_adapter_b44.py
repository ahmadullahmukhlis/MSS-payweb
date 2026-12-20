import pytest
from pyweb.cache_expiry_jitter_adapter import JitteredCache
class Cache:
    def __init__(self): self.data={};self.calls=[]
    def put(self,k,v,ttl): self.calls.append((k,v,ttl));self.data[k]=v;return ttl
    def get(self,k,d): return self.data.get(k,d)
    def forget(self,k): return self.data.pop(k,None)

def test_max_jitter():
    assert JitteredCache(Cache(),randbelow=lambda n:n-1).put('a',1,60)==50

def test_short_ttl():
    assert JitteredCache(Cache(),randbelow=lambda n:n-1).put('a',1,3)==1

def test_zero_spread():
    assert JitteredCache(Cache(),spread=0,randbelow=lambda n:0).put('a',1,10)==10

def test_one_second():
    assert JitteredCache(Cache(),randbelow=lambda n:n-1).put('a',1,1)==1

def test_negative_rng():
    with pytest.raises(ValueError): JitteredCache(Cache(),randbelow=lambda n:-1).put('a',1)

def test_invalid_rng_no_write():
    c=Cache()
    with pytest.raises(ValueError): JitteredCache(c,randbelow=lambda n:n).put('a',1)
    assert not c.calls

def test_boolean_rng():
    with pytest.raises(ValueError): JitteredCache(Cache(),randbelow=lambda n:True).put('a',1)

def test_ttl_cap():
    with pytest.raises(ValueError): JitteredCache(Cache()).put('a',1,2**31)

def test_get_default():
    assert JitteredCache(Cache()).get('a','fallback')=='fallback'

def test_forget_forwarded():
    c=Cache();j=JitteredCache(c,randbelow=lambda n:0);j.put('a',1)
    assert j.forget('a')==1 and j.get('a') is None
