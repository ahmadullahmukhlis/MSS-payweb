import pytest
from pyweb import cache_explicit_negative_lookup as m

class Cache:
    def __init__(self):self.data={};self.reads=0
    def get(self,key):self.reads+=1;return self.data.get(key)
    def put(self,key,value,ttl):self.data[key]=value
    def forget(self,key):return self.data.pop(key,None)

def test_batch_uncached_misses():
    n=m.NegativeLookup(Cache());n.remember("a",None);n.remember("b",0)
    assert m.negative_batch_load(n,["a","b","c"],lambda keys:dict.fromkeys(keys),cache_misses=False)=={"a":None,"b":0,"c":None}
    assert set(n.cache.data)=={"b"}

def test_refresh_skips_reads():
    n=m.NegativeLookup(Cache())
    assert m.negative_refresh_batch(n,["a"],lambda keys:{"a":1})=={"a":1}
    assert n.cache.reads==0

def test_load_budget_before_callback():
    n=m.NegativeLookup(Cache())
    with pytest.raises(ValueError):m.negative_batch_load(n,["a"],lambda _:pytest.fail("load"),max_load=0)

def test_invalid_callback_even_when_cached():
    n=m.NegativeLookup(Cache());n.remember("a",1)
    async def loader(key):return 2
    class AsyncLoader:
        async def __call__(self,key):return 2
    for callback in (loader,AsyncLoader()):
        with pytest.raises(TypeError,match="Expected synchronous loader"):
            m.negative_lookup_checked(n,"a",callback)
        assert n.cache.reads==0
        assert n.cache.data=={"a":m.negative_entry(1)}
    with pytest.raises(ValueError,match="Expected synchronous loader"):
        m.negative_lookup_checked(n,"a",None)
    assert n.cache.reads==0
    assert n.cache.data=={"a":m.negative_entry(1)}

def test_lookup_many_stages_before_write():
    n=m.NegativeLookup(Cache())
    def load(key):
        if key=="b":raise RuntimeError("failed")
        return 1
    with pytest.raises(RuntimeError):n.lookup_many(["a","b"],load)
    assert not n.cache.data
    assert n.lookup_many(["a"],lambda _:None,cache_misses=False)=={"a":None}
    assert not n.cache.data
