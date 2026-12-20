import pytest
from pyweb import storage_verified_cross_disk_transfer as m
from io import BytesIO
import hashlib
class Disk:
    def __init__(self,data=None):self.data=data or {}
    def open_read(self,n):return BytesIO(self.data[n])
    def put_stream(self,n,chunks,*,max_bytes):
        data=b"".join(chunks)
        if len(data)>max_bytes:raise ValueError("Too large")
        self.data[n]=data;return len(data)
def digest():return hashlib.sha256(b"abc").hexdigest()

def test_validate_transfer():
    with pytest.raises(ValueError):m.validate_transfer("x",3)

def test_read_chunks():
    with pytest.raises(ValueError):list(m.read_chunks(BytesIO(b"abc"),max_bytes=2))

def test_object_manifest():
    assert m.object_manifest(Disk({"a":b"abc"}),"a",max_bytes=3)["sha256"]==digest()

def test_verify_source():
    with pytest.raises(ValueError):m.verify_source(Disk({"a":b"x"}),"a",expected_sha256=digest(),max_bytes=3)

def test_transfer_checked():
    d=Disk();assert m.transfer_checked(Disk({"a":b"abc"}),d,"a","b",expected_sha256=digest(),max_bytes=3)==3

def test_transfer_buffered():
    d=Disk()
    with pytest.raises(ValueError):m.transfer_buffered(Disk({"a":b"x"}),d,"a","b",expected_sha256=digest())
    assert not d.data

def test_transfer_report():
    assert m.transfer_report(Disk({"a":b"abc"}),Disk(),"a","b",expected_sha256=digest(),max_bytes=3)["target"]=="b"

def test_verify_destination():
    assert m.verify_destination(Disk({"b":b"abc"}),"b",expected_sha256=digest(),max_bytes=3)["bytes"]==3

def test_transfer_verified():
    assert m.transfer_verified(Disk({"a":b"abc"}),Disk(),"a","b",expected_sha256=digest(),max_bytes=3)["manifest"]["bytes"]==3

def test_compare_disks():
    assert m.compare_disks(Disk({"a":b"abc"}),Disk({"b":b"abc"}),"a","b",max_bytes=3)
