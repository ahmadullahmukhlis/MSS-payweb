import hashlib
import pytest
from pyweb.filesystem import Storage

def test_verified_upload(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"old")
    with pytest.raises(ValueError):disk.put_verified("a",[b"new"],"0"*64,max_bytes=3,overwrite=True)
    assert disk.get("a")==b"old"
    assert disk.put_verified("b",[b"new"],hashlib.sha256(b"new").hexdigest(),max_bytes=3)==3

def test_exists_many(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"x")
    assert disk.exists_many(["a","b"])=={"a":True,"b":False}

def test_metadata_many(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"x")
    assert disk.metadata_many(["a"])["a"]["size"]==1

def test_checksum_many(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"x")
    assert disk.checksum_many(["a"])=={"a":hashlib.sha256(b"x").hexdigest()}

def test_bounded_batch_reads(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"x");disk.put("b",b"y")
    assert disk.get_many(["a","b"],max_bytes=2)=={"a":b"x","b":b"y"}
    with pytest.raises(ValueError):disk.get_many(["a","b"],max_bytes=1)
