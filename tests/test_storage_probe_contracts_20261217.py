import pytest
from pyweb import storage_disk_capability_probe as m
import hashlib
from pyweb.filesystem import Storage

@pytest.fixture
def disk(tmp_path):
    return Storage(tmp_path)

def test_probe_name():
    assert len(m.probe_name())==38

def test_validate_probe_payload():
    with pytest.raises(ValueError):m.validate_probe_payload(b"")

def test_probe_payload():
    assert len(m.random_probe_payload(10))==10

def test_roundtrip_probe(disk):
    assert m.roundtrip_probe(disk,b"x")=={"bytes":1,"sha256":hashlib.sha256(b"x").hexdigest()}
    assert not list(disk.root.iterdir())

def test_required_operations():
    assert m.required_operations(object())==("exists","put","open_read","delete")

def test_probe_status(disk):
    result=m.probe_status(disk,size=5)
    assert result["ready"] is True and result["bytes"]==5
    assert len(result["sha256"])==64
    assert not list(disk.root.iterdir())

def test_probe_disks():
    assert not m.probe_disks_sampled({"a":object()})["a"]["ready"]

def test_unready_disks():
    assert m.unready_disks({"a":{"ready":False}})==("a",)

def test_require_ready_disks():
    with pytest.raises(RuntimeError):m.require_ready_disks({"a":{"ready":False}})

def test_probe_report(disk):
    result=m.probe_report({"a":disk})
    assert result["ready"] is True and result["unready"]==()
    assert result["disks"]["a"]["ready"] is True
    assert not list(disk.root.iterdir())

def test_probe_report_mixed_readiness(disk):
    report=m.probe_report({"local":disk,"unsupported":object()},size=8)
    assert report["ready"] is False
    assert report["unready"]==("unsupported",)
    assert report["disks"]["local"]["bytes"]==8
    assert report["disks"]["unsupported"]["missing"]==("exists","put","open_read","delete")
    assert not list(disk.root.iterdir())

def test_probe_collision_preserves_existing_file(disk,monkeypatch):
    name="probe-existing"
    disk.put(name,b"original")
    monkeypatch.setattr(m.secrets,"token_hex",lambda size:"existing")
    result=m.probe_status(disk)
    assert result=={"ready":False,"error_type":"RuntimeError"}
    assert disk.get(name)==b"original"
    assert sorted(p.name for p in disk.root.iterdir())==[name]

def test_probe_rejects_legacy_overwriting_driver(disk):
    class Legacy(Storage):
        def put(self,name,data):
            pytest.fail("unsafe overwrite fallback must not execute")
    legacy=Legacy(disk.root)
    assert m.probe_status(legacy)=={"ready":False,"error_type":"TypeError"}
    assert not list(disk.root.iterdir())
