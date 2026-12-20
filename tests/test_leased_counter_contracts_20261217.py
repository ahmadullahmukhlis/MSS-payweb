import pytest
from pyweb import cache_keyed_counter_adapter as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d=None):return self.data.get(k,d)
    def put(self,k,v,t):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
class Leases:
    def acquire(self,k,t):return "token"
    def release(self,k,t):pass
def counter():return m.LeasedCounter(Cache(),Leases())

def test_counter_key():
    assert counter().counter_key("a").startswith("counter:")

def test_value():
    assert counter().value("a")==0

def test_mutate():
    assert counter().mutate("a",lambda n:n+3)==3

def test_decrement():
    assert counter().decrement("a",2)==-2

def test_reset():
    assert counter().reset("a",7)==7

def test_increment_bounded():
    with pytest.raises(ValueError):
        counter().increment_bounded("a",3,minimum=0,maximum=2)

def test_compare_and_set():
    c=counter();assert c.compare_and_set("a",0,2) and not c.compare_and_set("a",0,3)

def test_values():
    assert counter().values(["a","b"])=={"a":0,"b":0}

def test_with_lifetimes():
    assert counter().with_lifetimes(ttl=20,lease_seconds=5).ttl==20

def test_require_value():
    with pytest.raises(ValueError):
        counter().require_value("a",1)
