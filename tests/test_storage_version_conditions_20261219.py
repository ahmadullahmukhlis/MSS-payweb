import pytest
from pyweb import storage_object_version_condition as m
from io import BytesIO
from contextlib import nullcontext
class Disk:
    def __init__(self):self.data=b"abc"
    def open_read(self,n):return BytesIO(self.data)
    def put(self,n,data):self.data=data
def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("X"*64)

def test_bounded_digest():
    assert m.bounded_digest(Disk(),"a")["bytes"]==3

def test_matches_digest():
    assert not m.matches_digest(Disk(),"a","0"*64)

def test_require_digest():
    with pytest.raises(ValueError):m.require_digest(Disk(),"a","0"*64)

def test_replacement_plan():
    assert m.replacement_plan(b"x","0"*64)["bytes"]==1

def test_replace_bounded():
    d=Disk();assert m.replace_bounded(d,"a",b"x",m.bounded_digest(d,"a")["sha256"],lock=nullcontext()) and d.data==b"x"

def test_replace_required():
    with pytest.raises(ValueError):m.replace_required(Disk(),"a",b"x","0"*64,lock=nullcontext())

def test_replace_authorized():
    with pytest.raises(PermissionError):m.replace_authorized(Disk(),"a",b"x","0"*64,actor="u",authorize=lambda *a:False)

def test_version_report():
    assert not m.version_comparison_report(Disk(),"a","0"*64)["matches"]

def test_replace_report():
    assert m.replace_report(Disk(),"a",b"x","0"*64,lock=nullcontext())=={"applied":False,"bytes":0}
