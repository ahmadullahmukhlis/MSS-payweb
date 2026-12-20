import pytest
from pyweb import cache_bulk_read_through as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d=None):return self.data.get(k,d)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):return self.data.pop(k,None)
def adapter():return m.BulkCache(Cache())

def test_validate_keys():
    assert adapter().validate_keys(["a","a"])==("a",)

def test_cached_entries():
    a=adapter();a.cache.data["a"]=None;assert a.cached_entries(["a","b"])=={"a":None}

def test_missing_keys():
    assert adapter().missing_keys(["a"])==("a",)

def test_lookup_report():
    assert adapter().lookup_report(["a"])["missing"]==("a",)

def test_load_checked():
    assert adapter().load_checked(["a"],lambda k:{"a":1})=={"a":1}

def test_require_cached():
    with pytest.raises(LookupError):
        adapter().require_cached(["a"])

def test_put_many():
    a=adapter();assert a.put_many({"a":1})==1 and a.cache.data["a"]==1

def test_forget_many():
    a=adapter();a.put_many({"a":1});a.forget_many(["a"]);assert a.cache.data=={}

def test_refresh_many():
    a=adapter();a.put_many({"a":1});assert a.refresh_many(["a"],lambda k:{"a":2})=={"a":2}

def test_warm_report():
    assert adapter().warm_report(["a"],lambda k:{"a":2})["count"]==1
