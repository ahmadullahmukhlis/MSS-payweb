import pytest
from pyweb.cache_namespace_service_adapter import NamespacedCache
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d):return self.data.get(k,d)
    def put(self,k,v,t):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
def setup():return NamespacedCache(Cache(),'app')

def test_roundtrip():
    c=setup();c.put('a',1);assert c.get('a')==1

def test_default():
    assert setup().get('a',7)==7

def test_namespace_isolation():
    c=setup();c.put('a',1);assert NamespacedCache(c.cache,'other').get('a') is None

def test_child_isolation():
    c=setup();c.put('a',1);assert c.child('child').get('a') is None

def test_stable_child():
    c=setup();c.child('a').put('k',1);assert c.child('a').get('k')==1

def test_parent_isolation():
    c=setup();c.child('a').put('k',1);assert NamespacedCache(c.cache,'other').child('a').get('k') is None

def test_forget():
    c=setup();c.put('a',1);c.forget('a');assert c.get('a') is None

def test_invalid_child():
    with pytest.raises(ValueError):setup().child('')

def test_invalid_key():
    with pytest.raises(ValueError):setup().key('')

def test_invalid_ttl():
    with pytest.raises(ValueError):setup().put('a',1,True)
