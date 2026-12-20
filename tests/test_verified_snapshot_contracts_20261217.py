import pytest
from pyweb import storage_verified_read_snapshot as m
import hashlib
from io import BytesIO
class Disk:
    def open_read(self,name):return BytesIO(b"hello")
def digest():return hashlib.sha256(b"hello").hexdigest()

def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("x")

def test_snapshot():
    assert m.snapshot(Disk(),"a")["sha256"]==digest()

def test_matches_digest():
    assert m.matches_digest(b"hello",digest())

def test_require_digest():
    with pytest.raises(ValueError):m.require_digest(b"bad",digest())

def test_verified_text():
    assert m.verified_text(Disk(),"a",digest())=="hello"

def test_verified_json():
    with pytest.raises(ValueError):m.verified_json(Disk(),"a",digest())

def test_verified_slice():
    assert m.verified_slice(Disk(),"a",digest(),start=1,end=3)==b"el"

def test_verified_metadata():
    assert m.verified_metadata(Disk(),"a",digest())["bytes"]==5

def test_compare_snapshots():
    s=m.snapshot(Disk(),"a");assert m.compare_snapshots(s,s)

def test_require_snapshot_size():
    with pytest.raises(ValueError):m.require_snapshot_size(Disk(),"a",digest(),size=2)
