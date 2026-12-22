from pyweb import cache_stale_refresh_policy as m
import pytest
class Cache:
    def __init__(self): self.data={}
    def get(self,k,default=None): return self.data.get(k,default)
    def put(self,k,v,ttl): self.data[k]=v
    def forget(self,k): return self.data.pop(k,None)
def cache():
    c=m.StaleCache(Cache(),clock=lambda:10)
    c.cache.data={'a':{'value':1,'fresh_until':15,'expires':20},'b':{'value':2,'fresh_until':5,'expires':20}}
    return c

def test_stale_snapshot_inventory():
    assert m.stale_snapshot_inventory(cache(),['a','b'])['b']['state']=='stale'

def test_stale_refresh_plan():
    assert m.stale_refresh_plan(cache(),['a','b','c'])==('b','c')

def test_stale_refresh_budget():
    assert m.stale_refresh_budget(cache(),['a','b'],maximum=1)==('b',)

def test_stale_refresh_validated():
    assert m.stale_refresh_validated(cache(),'b',lambda:3,lambda v:v==3,fresh_seconds=5,stale_seconds=5)==3

def test_stale_refresh_batch_validated():
    assert m.stale_refresh_batch_validated(cache(),{'b':lambda:3},lambda k,v:True,fresh_seconds=5,stale_seconds=5)=={'b':3}

def test_stale_require_lifetime():
    assert m.stale_require_lifetime(cache(),'a',10)==1

def test_stale_authorized_read():
    assert m.stale_authorized_read(cache(),'b',actor=1,authorize=lambda *v:True,allow_stale=True)==2

def test_stale_inventory_counts():
    assert m.stale_inventory_counts(cache(),['a','b','c'])=={'fresh':1,'stale':1,'miss':1}

def test_stale_inventory_require_fresh():
    assert m.stale_inventory_require_fresh(cache(),['a'])=={'a':1}

def test_stale_refresh_plan_report():
    assert m.stale_refresh_plan_report(cache(),['a','b'])['refresh']==('b',)

def test_rejected_value():
    c=cache()
    with pytest.raises(ValueError): m.stale_refresh_validated(c,'b',lambda:9,lambda v:False,fresh_seconds=5,stale_seconds=5)
    assert c.read('b')==('stale',2)
