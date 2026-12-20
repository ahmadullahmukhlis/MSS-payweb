import pytest
from pyweb import storage_bounded_range_reader as m
from io import BytesIO
class Disk:
    def open_read(self,name):return BytesIO(b"abcdef")

def test_validate_range():
    with pytest.raises(ValueError):m.validate_range(3,2)

def test_range_length():
    assert m.range_length(1,3)==3

def test_object_size():
    assert m.object_size(Disk(),"a")==6

def test_suffix_range():
    assert m.suffix_range(6,2)==(4,5)

def test_range_report():
    assert m.range_report(Disk(),"a",1,3)["bytes"]==3

def test_collect_range():
    assert m.collect_range(Disk(),"a",1,3)==b"bcd"

def test_read_suffix():
    assert m.read_suffix(Disk(),"a",2)==b"ef"

def test_validate_ranges():
    with pytest.raises(ValueError):m.validate_ranges([(0,2),(3,5)],max_bytes=5)

def test_collect_ranges():
    assert m.collect_ranges(Disk(),"a",[(0,1),(4,5)])==(b"ab",b"ef")

def test_range_digest():
    import hashlib
    assert m.range_digest(Disk(),"a",0,1)==hashlib.sha256(b"ab").hexdigest()
