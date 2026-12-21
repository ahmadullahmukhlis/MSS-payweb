from pyweb import cache_stale_refresh_policy as m
import pytest
class Cache:
    def __init__(self): self.data={}
    def put(self,k,v,ttl): self.data[k]=v
    def get(self,k): return self.data.get(k)
def sample():
    clock=[100];c=m.StaleCache(Cache(),clock=lambda:clock[0])
    c.put('a',1,fresh_seconds=10,stale_seconds=10)
    c.put('b',2,fresh_seconds=2,stale_seconds=20)
    clock[0]=105
    return c

def test_fresh_keys():
    assert m.fresh_keys(sample(),['a','b','c'])==('a',)

def test_stale_keys():
    assert m.stale_keys(sample(),['a','b'])==('b',)

def test_missing_cache_keys():
    assert m.missing_cache_keys(sample(),['a','c'])==('c',)

def test_refresh_candidates():
    assert m.refresh_candidates(sample(),['a','b','c'])==('b','c')

def test_serve_inventory():
    assert m.serve_inventory(sample(),['a','b','c'],allow_stale=False)=={'a':1}

def test_lifetime_inventory():
    assert m.lifetime_inventory(sample(),['a'])['a']['fresh']==5

def test_refresh_inventory_report():
    assert m.refresh_inventory_report(sample(),['a','b','c'])=={'fresh':('a',),'stale':('b',),'missing':('c',)}

def test_refresh_selected():
    assert m.refresh_selected(sample(),{'a':lambda:3,'b':lambda:4},fresh_seconds=5,stale_seconds=5)=={'b':4}

def test_require_fresh_inventory():
    assert m.require_fresh_inventory(sample(),['a'])=={'a':1}

def test_record_remaining():
    assert m.record_remaining({'value':1,'fresh_until':10,'expires':20},12)=={'state':'stale','fresh':0,'total':8}

def test_missing_fresh():
    with pytest.raises(LookupError): m.require_fresh_inventory(sample(),['b'])
