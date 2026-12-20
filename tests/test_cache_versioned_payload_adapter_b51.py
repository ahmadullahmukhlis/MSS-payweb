import pytest
from pyweb.cache_versioned_payload_adapter import VersionedPayloadCache
class Cache:
    def __init__(self):self.data={};self.ttl={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,t):self.data[k]=v;self.ttl[k]=t
    def forget(self,k):self.data.pop(k,None)
def setup():
    c=Cache();return VersionedPayloadCache(c,2)

def test_current():
    c=setup();c.put('a',3);assert c.get('a')==3

def test_missing():
    assert setup().get('a',7)==7

def test_null():
    c=setup();c.put('a',None);assert c.get('a',7) is None

def test_stale():
    c=setup();c.cache.data['a']={'schema':1,'data':3};assert c.get('a',7)==7

def test_migrate():
    c=setup();c.cache.data['a']={'schema':1,'data':3};assert c.get('a',migrate=lambda v,d:v+d,ttl=9)==4 and c.cache.data['a']=={'schema':2,'data':4} and c.cache.ttl['a']==9

def test_future():
    c=setup();c.cache.data['a']={'schema':3,'data':1};assert c.get('a',7,migrate=lambda *a:pytest.fail('future'))==7

def test_boolean():
    c=VersionedPayloadCache(Cache(),1);c.cache.data['a']={'schema':True,'data':3};assert c.get('a',7)==7

def test_malformed():
    c=setup();c.cache.data['a']={'schema':2};assert c.get('a',7)==7

def test_bad_ttl():
    with pytest.raises(ValueError):setup().put('a',1,ttl=True)

def test_migration_failure():
    c=setup();c.cache.data['a']={'schema':1,'data':3}
    def fail(*a):raise RuntimeError('migration')
    with pytest.raises(RuntimeError):c.get('a',migrate=fail)
    assert c.cache.data['a']['schema']==1
