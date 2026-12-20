import pytest
from io import BytesIO
from contextlib import contextmanager
from pyweb.storage_bounded_range_reader import read_range
class Disk:
    def __init__(self,cls=BytesIO): self.cls=cls;self.closed=False
    @contextmanager
    def open_read(self,name):
        with self.cls(b'abcdef') as stream:
            try: yield stream
            finally: self.closed=True
def run(start=0,end=5,**kw): return list(read_range(Disk(),'a',start,end,**kw))

def test_range():
    assert run(1,4)==[b'bcde']

def test_chunks():
    assert run(chunk_size=2)==[b'ab',b'cd',b'ef']

def test_single():
    assert run(5,5)==[b'f']

def test_outside():
    with pytest.raises(ValueError): run(0,6)

def test_negative():
    with pytest.raises(ValueError): run(-1,1)

def test_boolean():
    with pytest.raises(ValueError): run(True,1)

def test_budget():
    with pytest.raises(ValueError): run(max_bytes=5)

def test_exact_budget():
    assert run(max_bytes=6)==[b'abcdef']

def test_oversized_read():
    class Bad(BytesIO):
        def read(self,n): return super().read(n+1)
    with pytest.raises(IOError): list(read_range(Disk(Bad),'a',0,1,chunk_size=1))

def test_close_early():
    d=Disk();g=read_range(d,'a',0,5,chunk_size=1);next(g);g.close()
    assert d.closed
