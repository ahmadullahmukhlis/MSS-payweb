import pytest
from pyweb import storage_atomic_copy_budget as m
from pathlib import Path
from io import BytesIO
class Disk:
    def __init__(self):self.data={"a":b"abc"}
    def path(self,n):return Path(n)
    def open_read(self,n):return BytesIO(self.data[n])
    def put_stream(self,n,chunks,*,max_bytes):
        raw=b"".join(chunks)
        if len(raw)>max_bytes:raise ValueError("Too large")
        self.data[n]=raw
        return len(raw)

def test_validate_copy_limit():
    with pytest.raises(ValueError):m.validate_copy_limit(True)

def test_copy_paths():
    with pytest.raises(ValueError):m.copy_paths(Disk(),"a","a")

def test_source_size():
    assert m.source_size(Disk(),"a")==3

def test_copy_plan():
    assert not m.copy_plan(Disk(),"a","b",max_bytes=2)["fits"]

def test_require_copy_plan():
    with pytest.raises(ValueError):m.require_copy_plan(Disk(),"a","b",max_bytes=2)

def test_copy_checked():
    d=Disk();m.copy_checked(d,"a","b",max_bytes=3);assert d.data["b"]==b"abc"

def test_copy_authorized():
    with pytest.raises(PermissionError):m.copy_authorized(Disk(),"a","b",actor="u",authorize=lambda *a:False,max_bytes=3)

def test_copy_batch_plan():
    with pytest.raises(ValueError):m.copy_batch_plan(Disk(),[("a","b"),("a","b")],max_bytes=3,max_total=6)

def test_copy_batch_report():
    assert m.copy_batch_report(Disk(),[("a","b")],max_bytes=3,max_total=3)["bytes"]==3

def test_copy_digest():
    import hashlib
    d=Disk();m.copy_digest(d,"a","b",max_bytes=3,expected=hashlib.sha256(b"abc").hexdigest());assert d.data["b"]==b"abc"
