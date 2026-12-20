import pytest
from pyweb.cache_bulk_read_through import BulkCache
class Cache:
    def __init__(self): self.data={};self.writes=[]
    def get(self,k,d): return self.data.get(k,d)
    def put(self,k,v,ttl): self.data[k]=v;self.writes.append((k,v,ttl))
def setup(): return BulkCache(Cache())

def test_empty():
    assert setup().get_many([],lambda _:pytest.fail('loader'))=={}

def test_deduplicated():
    assert setup().get_many(['a','a'],lambda k:{k[0]:1})=={'a':1}

def test_null_hit():
    b=setup();b.cache.data['a']=None
    assert b.get_many(['a'],lambda _:pytest.fail('loader'))=={'a':None}

def test_miss_order():
    assert setup().get_many(['b','a'],lambda k:dict(zip(k,[1,2])))=={'b':1,'a':2}

def test_ttl_forwarded():
    b=setup();b.get_many(['a'],lambda _:{'a':1},ttl=7)
    assert b.cache.writes==[('a',1,7)]

def test_incomplete_no_write():
    b=setup()
    with pytest.raises(ValueError): b.get_many(['a','b'],lambda _:{'a':1})
    assert not b.cache.writes

def test_extra_key():
    with pytest.raises(ValueError): setup().get_many(['a'],lambda _:{'a':1,'b':2})

def test_scalar():
    with pytest.raises(ValueError): setup().get_many('a',lambda _: {})

def test_unhashable():
    with pytest.raises(ValueError): setup().get_many([[]],lambda _: {})

def test_raw_budget():
    with pytest.raises(ValueError): setup().get_many(['a']*1001,lambda _: {})
