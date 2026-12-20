import pytest
import hashlib
from contextlib import contextmanager
from io import BytesIO
from pyweb.storage_verified_read_snapshot import verified_read
class Disk:
    def __init__(self,data,cls=BytesIO):self.data=data;self.cls=cls;self.closed=False
    @contextmanager
    def open_read(self,n):
        with self.cls(self.data) as stream:
            try:yield stream
            finally:self.closed=True
def sha(v):return hashlib.sha256(v).hexdigest()

def test_verified():
    assert verified_read(Disk(b'abc'),'a',sha(b'abc'))==b'abc'

def test_exact():
    assert verified_read(Disk(b'abc'),'a',sha(b'abc'),expected_bytes=3)==b'abc'

def test_empty():
    assert verified_read(Disk(b''),'a',sha(b''),max_bytes=0)==b''

def test_short():
    with pytest.raises(ValueError):verified_read(Disk(b'abc'),'a',sha(b'abc'),expected_bytes=4)

def test_long():
    with pytest.raises(ValueError):verified_read(Disk(b'abc'),'a',sha(b'abc'),expected_bytes=2)

def test_digest():
    with pytest.raises(ValueError):verified_read(Disk(b'abc'),'a',sha(b'bad'))

def test_byte_cap():
    with pytest.raises(ValueError):verified_read(Disk(b'abc'),'a',sha(b'abc'),max_bytes=2)

def test_partial_read():
    class Short(BytesIO):
        def read(self,n):return super().read(min(n,1))
    assert verified_read(Disk(b'abc',Short),'a',sha(b'abc'))==b'abc'

def test_cleanup():
    d=Disk(b'abc')
    with pytest.raises(ValueError):verified_read(d,'a',sha(b'abc'),max_bytes=2)
    assert d.closed

def test_invalid_length():
    with pytest.raises(ValueError):verified_read(Disk(b'abc'),'a',sha(b'abc'),expected_bytes=True)
