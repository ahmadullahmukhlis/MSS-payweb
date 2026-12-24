import io
import hashlib
import pytest
from pyweb.storage_bounded_range_reader import (
    collect_ranges,read_suffix,range_reassemble,range_checkpoint,range_checkpoint_read,
    range_collect_snapshot,
)

class Storage:
    def __init__(self,*versions):
        self.versions=versions
        self.opens=0
    def open_read(self,name):
        data=self.versions[min(self.opens,len(self.versions)-1)]
        self.opens+=1
        return io.BytesIO(data)

def test_suffix_uses_same_handle_for_size_and_bytes():
    store=Storage(b"abcdef",b"changed")
    assert read_suffix(store,"x",2)==b"ef"
    assert store.opens==1

def test_multi_range_uses_one_handle():
    store=Storage(b"abcdef",b"xxxxxx")
    assert collect_ranges(store,"x",[(0,1),(4,5)])==(b"ab",b"ef")
    assert store.opens==1

def test_reassemble_rejects_changed_size():
    with pytest.raises(ValueError,match="size changed"):
        range_reassemble(Storage(b"abcdx"),"x",[(0,1),(2,3)],size=4)

def test_checkpoint_validates_same_handle_size_and_digest():
    store=Storage(b"abcd",b"abcdx")
    checkpoint=range_checkpoint(4,[(0,1),(2,3)])
    digests=[hashlib.sha256(v).hexdigest() for v in (b"ab",b"cd")]
    assert range_checkpoint_read(store,"x",checkpoint,digests,actor="u",authorize=lambda *a:True)==((0,b"ab"),(1,b"cd"))
    assert store.opens==1

def test_checkpoint_size_mismatch():
    checkpoint=range_checkpoint(4,[(0,3)])
    with pytest.raises(ValueError,match="size changed"):
        range_checkpoint_read(Storage(b"abcde"),"x",checkpoint,[hashlib.sha256(b"abcd").hexdigest()],actor="u",authorize=lambda *a:True)

def test_invalid_size_rejected_before_open():
    store=Storage(b"abc")
    with pytest.raises(ValueError):
        range_collect_snapshot(store,"x",[(0,1)],expected_size=True)
    assert store.opens==0
