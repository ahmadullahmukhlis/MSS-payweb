import pytest
from pyweb.services import Cache
from pyweb.cache_stampede_control import CachedLoader
class Lease:
    def __init__(self,owner='owner'):self.owner=owner;self.calls=[];self.released=[]
    def acquire(self,k,t):self.calls.append((k,t));return self.owner
    def release(self,k,o):self.released.append((k,o))
def setup(owner='owner'):
    l=Lease(owner);p=[];c=CachedLoader(Cache(),l,clock=lambda:0,pause=p.append);return c,l,p

def test_contract_1():
    c,l,p=setup();assert c.get('x',lambda:None) is None and c.get('x',lambda:1) is None and len(l.calls)==1

def test_contract_2():
    c,l,p=setup();assert c.get('x',lambda:7,lease=4)==7 and l.calls==[(c.lock_key('x'),4)]

def test_contract_3():
    c,l,p=setup();c.get('x',lambda:1);assert l.released==[(c.lock_key('x'),'owner')]

def test_contract_4():
    c,l,p=setup()
    def fail():raise RuntimeError('loader')
    with pytest.raises(RuntimeError):c.get('x',fail)
    assert l.released==[(c.lock_key('x'),'owner')]

def test_contract_5():
    c,l,p=setup(None)
    with pytest.raises(TimeoutError):c.get('x',lambda:1,max_attempts=3)
    assert len(l.calls)==3 and len(p)==2

def test_contract_6():
    c,l,p=setup(None)
    with pytest.raises(TimeoutError):c.get('x',lambda:1,wait=0)
    assert len(l.calls)==1 and not p

def test_contract_7():
    c,l,p=setup(None);c.cache.put('x',2);assert c.get('x',lambda:1)==2 and not l.calls

def test_contract_8():
    c,l,p=setup()
    with pytest.raises(ValueError):c.get('x',lambda:1,ttl=True)

def test_contract_9():
    c,l,p=setup()
    with pytest.raises(ValueError):c.get('x',lambda:1,max_attempts=0)

def test_contract_10():
    c,l,p=setup();c.clock=lambda:float('nan')
    with pytest.raises(ValueError):c.get('x',lambda:1)
