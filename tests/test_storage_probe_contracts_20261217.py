import pytest
from pyweb import storage_disk_capability_probe as m
from io import BytesIO
from unittest.mock import patch
class Disk:
    def __init__(self):self.data={}
    def exists(self,n):return n in self.data
    def put(self,n,d):self.data[n]=d
    def open_read(self,n):return BytesIO(self.data[n])
    def delete(self,n):self.data.pop(n,None)

def test_probe_name():
    assert len(m.probe_name())==38

def test_validate_probe_payload():
    with pytest.raises(ValueError):m.validate_probe_payload(b"")

def test_probe_payload():
    assert len(m.random_probe_payload(10))==10

def test_roundtrip_probe():
    d=Disk();assert m.roundtrip_probe(d,b"x")["bytes"]==1 and not d.data

def test_required_operations():
    assert m.required_operations(object())==("exists","put","open_read","delete")

def test_probe_status():
    assert m.probe_status(Disk(),size=5)["ready"]

def test_probe_disks():
    assert not m.probe_disks_sampled({"a":object()})["a"]["ready"]

def test_unready_disks():
    assert m.unready_disks({"a":{"ready":False}})==("a",)

def test_require_ready_disks():
    with pytest.raises(RuntimeError):m.require_ready_disks({"a":{"ready":False}})

def test_probe_report():
    assert m.probe_report({"a":Disk()})["ready"]
