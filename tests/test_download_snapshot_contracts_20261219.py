import pytest
from pyweb import storage_stream_download_response as m
from io import BytesIO
class Disk:
    def exists(self,n):return True
    def open_read(self,n):return BytesIO(b"abc")
def allow(*a):return True

def test_validate_download_limits():
    with pytest.raises(ValueError):m.validate_download_limits(1,0)

def test_read_snapshot():
    assert m.read_snapshot(Disk(),"a",actor=1,authorize=allow)==b"abc"

def test_snapshot_manifest():
    assert m.snapshot_manifest(b"x")["bytes"]==1

def test_verify_snapshot():
    assert not m.verify_snapshot(b"x","0"*64)

def test_snapshot_chunks():
    assert list(m.snapshot_chunks(b"abc",chunk_size=2))==[b"ab",b"c"]

def test_snapshot_headers():
    assert m.snapshot_headers(b"x")["Content-Digest"].startswith("sha-256=:")

def test_snapshot_response():
    assert m.snapshot_response(b"abc").headers["content-length"]=="3"

def test_download_checked():
    assert m.download_checked(Disk(),"x",actor=1,authorize=allow).status_code==200

def test_download_verified():
    with pytest.raises(ValueError):m.download_verified(Disk(),"a","0"*64,actor=1,authorize=allow)

def test_download_report():
    assert m.download_report(Disk(),"x",actor=1,authorize=allow)["bytes"]==3
