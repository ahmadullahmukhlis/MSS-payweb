import hashlib
from threading import Lock
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_encrypted_disk import EncryptedDisk

@pytest.fixture
def disks(tmp_path):
    storage=Storage(tmp_path)
    keys={"old":b"a"*32,"new":b"b"*32}
    old=EncryptedDisk(storage,keys,active_key="old")
    new=EncryptedDisk(storage,keys,active_key="new")
    old.put("one",b"hello")
    old.put("two",b"world")
    new.put("three",b"new")
    return storage,old,new

def test_authenticated_inventory_and_verified_read(disks):
    _,old,new=disks
    rows=new.plaintext_inventory(["two","three","one"])
    assert list(rows)==["two","three","one"]
    assert rows["one"]=={"key_id":"old","bytes":5,
        "sha256":hashlib.sha256(b"hello").hexdigest(),"needs_rotation":True}
    assert not rows["three"]["needs_rotation"]
    assert new.get_verified("one",rows["one"]["sha256"],size=5)==b"hello"
    with pytest.raises(ValueError):new.get_verified("one","0"*64)
    with pytest.raises(ValueError):new.plaintext_inventory(["one","two"],max_total=9)

def test_confirmed_rotation(disks):
    _,old,new=disks
    names=["one","three","two"]
    preview=new.rotation_preview(names)
    assert old.key_status("one")["key_id"]=="old"
    report=new.rotate_confirmed(names,preview["digest"],lock=Lock())
    assert report=={"rotated":("one","two"),"unchanged":("three",),
                    "pending":(),"uncertain":None,"error_type":None}
    assert new.get("one")==b"hello"
    assert new.key_status("one")["key_id"]=="new"
    with pytest.raises(ValueError):new.rotate_confirmed(names,preview["digest"],lock=Lock())

def test_changed_plaintext_invalidates_plan(disks):
    _,old,new=disks
    plan=new.rotation_preview(["one","two"])
    old.put("two",b"changed")
    with pytest.raises(ValueError):new.rotate_confirmed(["one","two"],plan["digest"],lock=Lock())
    assert new.key_status("one")["key_id"]=="old"

def test_failure_preserves_acknowledged_progress(disks,monkeypatch):
    _,old,new=disks
    names=["one","two","three"]
    preview=new.rotation_preview(names)
    original=new.put
    def write(name,data,**options):
        if name=="two":raise OSError("disk failure")
        return original(name,data,**options)
    monkeypatch.setattr(new,"put",write)
    report=new.rotate_confirmed(names,preview["digest"],lock=Lock())
    assert report["rotated"]==("one",)
    assert report["pending"]==("two","three")
    assert report["uncertain"]=="two" and report["error_type"]=="OSError"

def test_tampered_object_rejects_entire_preview(disks):
    storage,old,new=disks
    raw=storage.get("two")
    storage.put("two",raw[:-1]+bytes([raw[-1]^1]))
    with pytest.raises(ValueError):new.rotation_preview(["one","two"])
    assert new.key_status("one")["key_id"]=="old"
