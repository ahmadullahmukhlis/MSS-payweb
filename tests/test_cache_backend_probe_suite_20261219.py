import pytest
from pyweb import distributed_cache_backend_contract as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,default=None):return self.data.get(k,default)
    def put(self,k,v,ttl=30):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)

def test_validate_probe():
    with pytest.raises(ValueError):m.validate_probe(float("nan"))

def test_missing_operations():
    assert m.missing_operations(object())==("get","put","forget")

def test_probe_key():
    assert m.probe_key().startswith("contract:")

def test_roundtrip_probe():
    c=Cache();assert m.roundtrip_probe(c,None) and not c.data

def test_probe_defaults():
    assert m.probe_defaults(Cache())

def test_probe_types():
    assert all(m.probe_types(Cache()).values())

def test_backend_report():
    assert m.backend_report(Cache())["ready"]

def test_probe_backends():
    assert not m.probe_backends({"bad":object()})["bad"]["ready"]

def test_unready_backends():
    assert m.unready_backends({"a":{"ready":False}})==("a",)

def test_require_ready_backends():
    with pytest.raises(RuntimeError):m.require_ready_backends({})
