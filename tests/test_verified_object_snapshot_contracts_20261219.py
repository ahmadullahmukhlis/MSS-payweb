import pytest
from pyweb import storage_verified_read_snapshot as m
from io import BytesIO
class Disk:
    def open_read(self,n):return BytesIO(b"abc")
def expected():return m.hashlib.sha256(b"abc").hexdigest()

def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("x")

def test_validate_snapshot_limit():
    with pytest.raises(ValueError):m.validate_snapshot_limit(True)

def test_read_snapshot():
    assert m.read_snapshot(Disk(),"a")==b"abc"

def test_snapshot_manifest():
    assert m.snapshot_manifest(b"abc")["sha256"]==expected()

def test_require_snapshot():
    with pytest.raises(ValueError):m.require_snapshot(b"abc",expected(),size=2)

def test_read_verified():
    assert m.read_verified(Disk(),"x",expected(),size=3)==b"abc"

def test_authorized_snapshot():
    with pytest.raises(PermissionError):m.authorized_snapshot(Disk(),"a",expected(),actor=None,authorize=lambda *a:True)

def test_verified_report():
    assert m.verified_report(Disk(),"a",expected())["verified"]

def test_snapshot_difference():
    assert m.snapshot_difference(b"a",b"ab")=={"changed":True,"byte_delta":1}

def test_verified_batch():
    assert m.verified_batch(Disk(),[("a",expected())],actor=1,authorize=lambda *a:True)=={"a":b"abc"}
