import pytest
from pyweb import storage_disk_capability_probe as m
from io import BytesIO
class Disk:
    def __init__(self):self.data={}
    def exists(self,n):return n in self.data
    def put(self,n,v,*,overwrite=True):
        if not overwrite and n in self.data:raise FileExistsError(n)
        self.data[n]=v
    def open_read(self,n):return BytesIO(self.data[n])
    def delete(self,n):del self.data[n]
def test_missing_operations():
    assert m.missing_operations(object())==("exists","put","open_read","delete")

def test_validate_probe_payload():
    with pytest.raises(ValueError):m.validate_probe_payload(b"")

def test_probe_payload():
    d=Disk();assert m.probe_payload(d,b"abc")["bytes"]==3 and not d.data

def test_binary_probe():
    assert m.binary_probe(Disk())["bytes"]==256

def test_capability_report():
    assert m.capability_report(Disk())["ready"]

def test_validate_disks():
    with pytest.raises(ValueError):m.validate_disks({})

def test_probe_disks():
    assert not m.probe_disks({"a":object()})["a"]["ready"]

def test_unready_disks():
    assert m.unready_disks({"a":{"ready":False}})==("a",)

def test_require_ready_disks():
    with pytest.raises(RuntimeError):m.require_ready_disks({})

def test_fleet_report():
    assert m.fleet_report({"a":Disk()})["ready"]
