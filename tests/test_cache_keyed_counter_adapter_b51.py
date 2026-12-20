import pytest
from pyweb.cache_keyed_counter_adapter import LeasedCounter
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d):return self.data.get(k,d)
    def put(self,k,v,t):self.data[k]=v
class Leases:
    def __init__(self):self.released=[];self.token='token'
    def acquire(self,k,s):return self.token
    def release(self,k,t):self.released.append(t)
def setup(**kw):return LeasedCounter(Cache(),Leases(),**kw)

def test_increment():
    c=setup();assert c.increment('a')==1 and c.increment('a')==2

def test_decrement():
    assert setup().increment('a',-1)==-1

def test_isolation():
    c=setup();c.increment('a');assert c.increment('b')==1

def test_upper():
    c=setup(maximum=2);assert c.increment('a',2)==2
    with pytest.raises(OverflowError):c.increment('a')
    assert c.increment('a',0)==2

def test_lower():
    with pytest.raises(OverflowError):setup(minimum=-1).increment('a',-2)

def test_release():
    c=setup(maximum=0)
    with pytest.raises(OverflowError):c.increment('a')
    assert c.leases.released==['token']

def test_busy():
    c=setup();c.leases.token=None
    with pytest.raises(RuntimeError):c.increment('a')
    assert c.leases.released==[]

def test_invalid_amount():
    with pytest.raises(ValueError):setup().increment('a',True)

def test_invalid_stored():
    c=setup();c.increment('a');c.cache.data[next(iter(c.cache.data))]=True
    with pytest.raises(ValueError):c.increment('a')

def test_invalid_bounds():
    with pytest.raises(ValueError):setup(minimum=1)
