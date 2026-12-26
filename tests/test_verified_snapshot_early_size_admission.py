import hashlib
from contextlib import contextmanager
import io
import pytest
from pyweb.storage_verified_read_snapshot import verified_read,read_verified,require_snapshot_size,read_manifest_entry,verified_json

class Disk:
    def __init__(self,data):self.data=data;self.reads=[];self.opens=0;self.closes=0
    @contextmanager
    def open_read(self,name):
        self.opens+=1
        owner=self
        class Stream(io.BytesIO):
            def read(self,size=-1):
                owner.reads.append(size);return super().read(size)
        try:
            with Stream(self.data) as stream:yield stream
        finally:self.closes+=1

def digest(raw):return hashlib.sha256(raw).hexdigest()

@pytest.mark.parametrize("read",[
    lambda d:verified_read(d,"item",digest(b"abc"),expected_bytes=3),
    lambda d:read_verified(d,"item",digest(b"abc"),size=3),
    lambda d:require_snapshot_size(d,"item",digest(b"abc"),size=3),
    lambda d:read_manifest_entry(d,"item",{"size":3,"sha256":digest(b"abc")})
])
def test_expected_size_bounds_storage_reads(read):
    disk=Disk(b"x"*1000000)
    with pytest.raises(ValueError):read(disk)
    assert disk.reads==[4] and disk.opens==disk.closes==1
    disk=Disk(b"abc");assert read(disk)==b"abc"
    assert disk.reads==[4,1]
    disk=Disk(b"ab")
    with pytest.raises(ValueError):read(disk)

def test_invalid_size_before_storage_and_strict_verified_json():
    d=Disk(b"")
    for size in (-1,True,9):
        with pytest.raises(ValueError):read_verified(d,"item",digest(b""),size=size,max_bytes=8)
    assert d.opens==0
    assert read_verified(d,"item",digest(b""),size=0)==b""
    for raw in (b'{"x":1,"x":2}',b'{"x":1e999}',b'{"x":"\\ud800"}',b'['*70+b'0'+b']'*70):
        with pytest.raises(ValueError):verified_json(Disk(raw),"item",digest(raw))
    assert verified_json(Disk(b'{"x":1}'),"item",digest(b'{"x":1}'))=={"x":1}
