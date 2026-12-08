from pyweb.filesystem import Storage
from pyweb.storage_checksum_manifest import manifest,verify

def test_manifest(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abc")
    expected=manifest(disk,["a"])
    assert verify(disk,expected)==[]
    disk.put("a",b"changed")
    assert verify(disk,expected)==["a"]
