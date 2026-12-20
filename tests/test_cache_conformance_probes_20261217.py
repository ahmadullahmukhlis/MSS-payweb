import pytest
from pyweb import distributed_cache_backend_contract as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,default=None):return self.data.get(k,default)
    def put(self,k,v,ttl=30):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)

def test_required_operations():
    assert m.required_operations(object())==("get","put","forget")

def test_probe_key():
    assert len(m.probe_key())==41

def test_validate_probe_ttl():
    with pytest.raises(ValueError):m.validate_probe_ttl(True)

def test_probe_value():
    c=Cache();assert m.probe_value(c,None) and not c.data

def test_probe_types():
    assert all(m.probe_types(Cache()).values())

def test_backend_report():
    assert m.backend_report(Cache())["ready"]

def test_probe_backends():
    assert not m.probe_backends({"a":object()})["a"]["ready"]

def test_unready_backends():
    assert m.unready_backends({"a":{"ready":False}})==("a",)

def test_require_ready():
    with pytest.raises(RuntimeError):m.require_ready({})

def test_fleet_report():
    assert m.fleet_report({"a":Cache()})["ready"]
