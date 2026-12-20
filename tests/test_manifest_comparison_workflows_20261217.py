import pytest
from pyweb import storage_checksum_manifest as m
from io import BytesIO
import hashlib
class Storage:
    def __init__(self):self.data={"a":b"x","b":b"y"}
    def open_read(self,name):return BytesIO(self.data[name])
def entry(data):return {"size":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def test_validate_manifest():
    with pytest.raises(ValueError):
        m.validate_manifest({"a":{"size":True,"sha256":"a"*64}})

def test_manifest_size():
    assert m.manifest_size({"a":entry(b"abc")})==3

def test_manifest_digest():
    assert m.manifest_digest({"a":entry(b"x"),"b":entry(b"y")})==m.manifest_digest({"b":entry(b"y"),"a":entry(b"x")})

def test_select_manifest():
    assert m.select_manifest({"a":entry(b"x"),"b":entry(b"y")},["a"])=={"a":entry(b"x")}

def test_compare_manifests():
    assert m.compare_manifests({"a":entry(b"x")},{"a":entry(b"y"),"b":entry(b"x")})["changed"]==["a"]

def test_changed_bytes():
    assert m.changed_bytes({"a":entry(b"x")},{"a":entry(b"yz")})==2

def test_merge_manifests():
    with pytest.raises(ValueError):
        m.merge_manifests({"a":entry(b"x")},{"a":entry(b"y")})

def test_duplicate_content():
    assert m.duplicate_content({"a":entry(b"x"),"b":entry(b"x")})==(("a","b"),)

def test_manifest_report():
    assert m.manifest_report(Storage(),{"a":entry(b"x")})["unchanged"]==["a"]

def test_manifest_matches():
    assert not m.manifest_matches(Storage(),{"missing":entry(b"x")})
