import pytest
from pyweb import cache_stale_refresh_policy as m
from types import SimpleNamespace
class Cache:
    def __init__(self):self.data={}
    def put(self,k,v,ttl):self.data[k]=v
    def get(self,k):return self.data.get(k)
def stale():return m.StaleCache(Cache(),clock=lambda:100)

def test_validate_lifetimes():
    with pytest.raises(ValueError):m.validate_lifetimes(True,5)

def test_validate_record():
    with pytest.raises(ValueError):m.validate_record({"value":1})

def test_record_status():
    assert m.record_status({"value":1,"fresh_until":10,"expires":20},10)=="stale"

def test_read_checked():
    s=stale();s.put("a",None,fresh_seconds=5,stale_seconds=5);assert m.read_checked(s,"a")==("fresh",None)

def test_put_checked():
    s=stale();assert m.put_checked(s,"a",2,fresh_seconds=1,stale_seconds=1)==2

def test_remaining_lifetime():
    assert m.remaining_lifetime(stale(),"missing")["total"]==0

def test_refresh_locked():
    from contextlib import nullcontext
    assert m.refresh_locked(stale(),"a",lambda:3,lock=nullcontext(),fresh_seconds=1,stale_seconds=1)==3

def test_refresh_or_stale():
    from contextlib import nullcontext
    with pytest.raises(OSError):m.refresh_or_stale(stale(),"a",lambda:(_ for _ in ()).throw(OSError()),lock=nullcontext(),fresh_seconds=1,stale_seconds=1,fallback_errors=(OSError,))

def test_lookup_many():
    assert m.lookup_many(stale(),["a"])=={"a":("miss",None)}

def test_freshness_report():
    assert m.freshness_report(stale(),["a"])["states"]=={"miss":1}
