import pytest
from pyweb.cache_keyed_counter_adapter import LeasedCounter

class Cache:
    def __init__(self):self.rows={}
    def get(self,k,default=None):return self.rows.get(k,default)
    def put(self,k,v,ttl):self.rows[k]=v

class Leases:
    def acquire(self,k,seconds):return "token"
    def release(self,k,token):return True

def test_legacy_bounds():
    counter=LeasedCounter(Cache(),Leases(),minimum=-3,maximum=3)
    counter.reset("a",2)
    with pytest.raises(ValueError):counter.mutate("a",lambda v:4)
    with pytest.raises(ValueError):counter.compare_and_set("a",2,4)
    assert counter.value("a")==2
    assert counter.compare_and_set("a",2,3)
    copy=counter.with_lifetimes(ttl=120,lease_seconds=5)
    assert copy.minimum==-3 and copy.maximum==3
    with pytest.raises(ValueError):copy.reset("a",4)
    assert copy.value("a")==3
