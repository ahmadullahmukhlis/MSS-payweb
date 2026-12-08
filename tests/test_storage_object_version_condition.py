import hashlib
from threading import Lock
from pyweb.filesystem import Storage
from pyweb.storage_object_version_condition import replace_if_digest

def test_replace(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"old")
    lock=Lock()
    old=hashlib.sha256(b"old").hexdigest()
    assert replace_if_digest(disk,"a",b"new",old,lock=lock)
    assert not replace_if_digest(disk,"a",b"stale",old,lock=lock)
    assert disk.get("a")==b"new"
