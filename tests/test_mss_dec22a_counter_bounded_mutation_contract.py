import pytest
from pyweb.cache_keyed_counter_adapter import LeasedCounter
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d):return self.data.get(k,d)
    def put(self,k,v,ttl):self.data[k]=v
class Lease:
    def acquire(self,k,ttl):return "token"
    def release(self,k,t):pass
@pytest.fixture
def c():return LeasedCounter(Cache(),Lease(),minimum=-5,maximum=5)

def test_bounded_value(c):
    assert c.bounded_value("a")==0

def test_bounded_mutate(c):
    assert c.bounded_mutate("a",lambda n:n+2)==2

def test_bounded_reset(c):
    assert c.bounded_reset("a",3)==3

def test_bounded_compare_set(c):
    assert c.bounded_compare_set("a",0,4)

def test_bounded_clamp_add(c):
    assert c.bounded_clamp_add("a",10)==5

def test_bounded_capacity(c):
    assert c.bounded_capacity("a")=={"value":0,"increase":5,"decrease":5}

def test_bounded_values(c):
    assert c.bounded_values(["a","b"])=={"a":0,"b":0}

def test_bounded_total(c):
    assert c.bounded_total(["a"])==0

def test_bounded_report(c):
    assert c.bounded_report(["a"])["total"]==0

def test_bounded_with_lifetimes(c):
    assert c.bounded_with_lifetimes(ttl=2,lease_seconds=1).maximum==5

def test_reject_out_of_bounds(c):
    with pytest.raises(ValueError):c.bounded_reset("a",6)
    assert c.bounded_value("a")==0
