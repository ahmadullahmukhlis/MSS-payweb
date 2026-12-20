import pytest
from pyweb import storage_atomic_copy_budget as m
from io import BytesIO
class Disk:
    def __init__(self):self.data={"a":b"abc"}
    def path(self,n):return n
    def open_read(self,n):return BytesIO(self.data[n])
    def put_stream(self,n,chunks,*,max_bytes):
        data=b"".join(chunks)
        if len(data)>max_bytes:raise ValueError("Too large")
        self.data[n]=data
        return len(data)

def test_validate_copy_budget():
    with pytest.raises(ValueError):m.validate_copy_budget(True)

def test_validate_copy_paths():
    with pytest.raises(ValueError):m.validate_copy_paths(Disk(),"a","a")

def test_source_size():
    assert m.source_size(Disk(),"a")==3

def test_copy_plan():
    assert not m.copy_path_plan(Disk(),"a","b",max_bytes=2)["fits"]

def test_checked_chunks():
    with pytest.raises(ValueError):list(m.checked_chunks(BytesIO(b"abc"),max_bytes=2))

def test_copy_checked():
    d=Disk();assert m.copy_checked(d,"a","b",max_bytes=3)==3 and d.data["b"]==b"abc"

def test_copy_with_manifest():
    assert m.copy_with_manifest(Disk(),"a","b",max_bytes=3)["bytes"]==3

def test_copy_expected():
    d=Disk()
    with pytest.raises(ValueError):m.copy_expected(d,"a","b",expected="0"*64,max_bytes=3)
    assert "b" not in d.data

def test_compare_objects():
    d=Disk();m.copy_checked(d,"a","b",max_bytes=3);assert m.compare_objects(d,"a","b",max_bytes=3)

def test_copy_verified():
    assert m.copy_verified(Disk(),"a","b",max_bytes=3)["bytes"]==3
