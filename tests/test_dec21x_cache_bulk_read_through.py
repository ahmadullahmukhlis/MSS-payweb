import pytest
from pyweb.cache_bulk_read_through import *
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d=None):return self.data.get(k,d)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):return self.data.pop(k,None) is not None
def bulk():return BulkCache(Cache())
def valid(k,v):return type(v) is int
def load(keys):return dict.fromkeys(keys,1)
def test_ttl():
    with pytest.raises(ValueError):bulk_ttl_policy(0)
def test_values():
    with pytest.raises(ValueError):bulk_validate_values({"a":"x"},["a"],valid)
def test_scope():assert bulk_scoped_keys(bulk(),"a",["x"])!=bulk_scoped_keys(bulk(),"b",["x"])
def test_read():assert bulk_scoped_read(bulk(),"a",["x"],load,validate=valid)=={"x":1}
def test_authorize():
    with pytest.raises(PermissionError):bulk_authorized_read(bulk(),"a",["x"],load,actor=None,authorize=lambda *_:True,validate=valid)
def test_forget():
    b=bulk();bulk_scoped_read(b,"a",["x"],load,validate=valid);assert bulk_scoped_forget(b,"a",["x"])=={"x":True}
def test_refresh():
    b=bulk();b.put_many({"a":2});assert bulk_selective_refresh(b,["a","b"],load,lambda *_:False,validate=valid)=={"a":2,"b":1}
def test_report():assert bulk_refresh_report(bulk(),["a"],load,validate=valid)["count"]==1
def test_invalid():
    b=bulk();b.put_many({"a":"bad"});assert bulk_invalid_keys(b,["a"],valid)==("a",)
def test_purge():
    b=bulk();b.put_many({"a":"bad"});assert bulk_purge_invalid(b,["a"],valid)=={"a":True}
