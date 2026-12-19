import pytest
from pyweb import storage_bounded_range_reader as m
from io import BytesIO
class Disk:
    def open_read(self,n):return BytesIO(b"abcdef")
def test_validate_range():
    with pytest.raises(ValueError):m.validate_range(True,2)

def test_range_length():
    assert m.range_length(1,3)==3

def test_object_size():
    assert m.object_size(Disk(),"a")==6

def test_range_plan():
    assert m.range_plan(6,1,3)["length"]==3

def test_suffix_range():
    assert m.suffix_range(6,2)["start"]==4

def test_collect_range():
    assert m.collect_range(Disk(),"a",1,3)==b"bcd"

def test_range_digest():
    import hashlib
    assert m.range_digest(Disk(),"a",0,0)==hashlib.sha256(b"a").hexdigest()

def test_range_windows():
    assert list(m.range_windows(0,4,window=2))==[(0,1),(2,3),(4,4)]

def test_authorized_range():
    with pytest.raises(PermissionError):m.authorized_range(Disk(),"a",0,1,actor="u",authorize=lambda *a:False)

def test_range_report():
    assert m.range_report(Disk(),"a",0,5)["size"]==6
