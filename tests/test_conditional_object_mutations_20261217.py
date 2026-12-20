import pytest
from pyweb import storage_object_version_condition as m
import hashlib
from io import BytesIO
from contextlib import nullcontext
class Disk:
    def __init__(self):self.data=b"old"
    def open_read(self,n):return BytesIO(self.data)
    def put(self,n,d):self.data=d
def digest(data=b"old"):return hashlib.sha256(data).hexdigest()

def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("0"*63)

def test_bounded_read():
    with pytest.raises(ValueError):m.bounded_read(Disk(),"a",max_bytes=2)

def test_object_digest():
    assert m.object_digest(Disk(),"a")==digest()

def test_matches_version():
    assert m.matches_version(Disk(),"a",digest())

def test_version_report():
    assert m.version_report(Disk(),"a")["bytes"]==3

def test_require_version():
    with pytest.raises(RuntimeError):m.require_version(Disk(),"a",digest(b"other"))

def test_replace_checked():
    d=Disk();assert m.replace_checked(d,"a",b"new",digest(),lock=nullcontext()) and d.data==b"new"

def test_transform_if_digest():
    d=Disk();assert m.transform_if_digest(d,"a",lambda b:b.upper(),digest(),lock=nullcontext())==digest(b"OLD")

def test_replace_or_conflict():
    with pytest.raises(RuntimeError):m.replace_or_conflict(Disk(),"a",b"new",digest(b"bad"),lock=nullcontext())

def test_append_if_digest():
    d=Disk();assert m.append_if_digest(d,"a",b"!",digest(),lock=nullcontext())==digest(b"old!")
