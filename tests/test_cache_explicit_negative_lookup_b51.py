import pytest
from pyweb.cache_explicit_negative_lookup import NegativeLookup
class Cache:
    def __init__(self):self.data={};self.ttl={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,t):self.data[k]=v;self.ttl[k]=t
    def forget(self,k):return self.data.pop(k,None)
def setup():return NegativeLookup(Cache(),hit_ttl=9,miss_ttl=2)

def test_hit():
    n=setup();assert n.lookup('a',lambda:1)==1 and n.lookup('a',lambda:2)==1

def test_negative():
    n=setup();n.lookup('a',lambda:None);assert n.lookup('a',lambda:1) is None

def test_hit_ttl():
    n=setup();n.lookup('a',lambda:0);assert n.cache.ttl['a']==9

def test_miss_ttl():
    n=setup();n.lookup('a',lambda:None);assert n.cache.ttl['a']==2

def test_refresh():
    n=setup();n.lookup('a',lambda:1);assert n.lookup('a',lambda:2,refresh=True)==2

def test_uncached_miss():
    n=setup();n.lookup('a',lambda:None,cache_misses=False);assert 'a' not in n.cache.data

def test_bypass_negative():
    n=setup();n.lookup('a',lambda:None);assert n.lookup('a',lambda:3,cache_misses=False)==3

def test_invalidate():
    n=setup();n.lookup('a',lambda:1);n.invalidate('a');assert n.lookup('a',lambda:2)==2

def test_invalid_policy():
    with pytest.raises(ValueError):setup().lookup('a',lambda:1,refresh=1)

def test_invalid_ttl():
    with pytest.raises(ValueError):NegativeLookup(Cache(),hit_ttl=2**31)
