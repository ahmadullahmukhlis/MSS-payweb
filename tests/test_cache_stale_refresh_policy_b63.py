import pytest
from pyweb.services import Cache
from pyweb.cache_stale_refresh_policy import StaleCache
def setup():
    now=[0];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('x',None,fresh_seconds=2,stale_seconds=3);return c,now
def fail():raise RuntimeError('load')
def refresh(c,loader=fail,**kw):return c.refresh('x',loader,fresh_seconds=2,stale_seconds=3,**kw)

def test_contract_1():
    c,t=setup();assert c.read('x')==('fresh',None)

def test_contract_2():
    c,t=setup();t[0]=2;assert c.read('x')==('stale',None)

def test_contract_3():
    c,t=setup();t[0]=5;assert c.read('x')==('miss',None)

def test_contract_4():
    c,t=setup();t[0]=2;assert refresh(c,stale_on_error=True) is None

def test_contract_5():
    c,t=setup();t[0]=5
    with pytest.raises(RuntimeError):refresh(c,stale_on_error=True)

def test_contract_6():
    c,t=setup();t[0]=2
    with pytest.raises(RuntimeError):refresh(c)

def test_contract_7():
    c,t=setup();t[0]=2;assert refresh(c,lambda:7)==7 and c.read('x')==('fresh',7)

def test_contract_8():
    c,t=setup();c.cache.put('x',{'value':7});assert c.read('x')==('miss',None)

def test_contract_9():
    c,t=setup();t[0]=float('nan')
    with pytest.raises(ValueError):c.read('x')

def test_contract_10():
    c,t=setup();seen=[]
    with pytest.raises(ValueError):c.refresh('x',lambda:seen.append(1),fresh_seconds=0,stale_seconds=2)
    assert seen==[]
