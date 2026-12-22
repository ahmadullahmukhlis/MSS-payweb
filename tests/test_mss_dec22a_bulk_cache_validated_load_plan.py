from pyweb import cache_bulk_read_through as m
import pytest
class Cache:
    def __init__(self): self.data={'a':1}
    def get(self,k,d=None): return self.data.get(k,d)
    def put(self,k,v,ttl): self.data[k]=v
    def forget(self,k): return self.data.pop(k,None)
def bulk(): return m.BulkCache(Cache())
def loader(keys): return {k:2 for k in keys}
def valid(k,v): return type(v) is int

def test_bulk_load_plan():
    assert m.bulk_load_plan(bulk(),['a','b'],valid)['missing']==('b',)

def test_bulk_load_validated():
    assert m.bulk_load_validated(bulk(),['a','b'],loader,validate=valid)=={'a':1,'b':2}

def test_bulk_load_authorized():
    assert m.bulk_load_authorized(bulk(),['a'],loader,actor='a',authorize=lambda *v:True,validate=valid)=={'a':1}

def test_bulk_require_valid_hits():
    assert m.bulk_require_valid_hits(bulk(),['a'],valid)=={'a':1}

def test_bulk_plan_counts():
    assert m.bulk_plan_counts(m.bulk_load_plan(bulk(),['a','b'],valid))['hits']==1

def test_bulk_validate_budget():
    assert m.bulk_validate_budget(bulk(),['a'],valid,max_load=0)['hits']=={'a':1}

def test_bulk_load_budgeted():
    assert m.bulk_load_budgeted(bulk(),['a','b'],loader,validate=valid,max_load=1)['b']==2

def test_bulk_refresh_validated():
    assert m.bulk_refresh_validated(bulk(),['a','b'],loader,validate=valid)==2

def test_bulk_validate_existing():
    assert m.bulk_validate_existing(bulk(),['a','b'],valid)['valid']==('a',)

def test_bulk_load_plan_report():
    assert m.bulk_load_plan_report(bulk(),['a','b'],valid)['load_keys']==('b',)

def test_bad_loader_no_write():
    b=bulk()
    with pytest.raises(ValueError): m.bulk_load_validated(b,['b'],lambda k:{'b':'bad'},validate=valid)
    assert b.cache.data=={'a':1}
