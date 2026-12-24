import io
import pytest
from pyweb.storage_atomic_copy_budget import copy_bounded,copy_checked,copy_authorized

class Storage:
    def __init__(self,*versions):
        self.versions=versions
        self.opens=0
        self.data={}
    def path(self,name):
        return name
    def open_read(self,name):
        value=self.versions[min(self.opens,len(self.versions)-1)]
        self.opens+=1
        return io.BytesIO(value) if isinstance(value,bytes) else value
    def put_stream(self,name,chunks,**options):
        if not options.get("overwrite",True) and name in self.data:
            raise FileExistsError(name)
        raw=b"".join(chunks)
        self.data[name]=raw
        return name

@pytest.mark.parametrize("value",[None,"",bytearray(),b"x"*65537])
def test_invalid_read_not_eof(value):
    class Stream(io.BytesIO):
        def read(self,size):
            return value
    store=Storage(Stream())
    store.data["dest"]=b"original"
    with pytest.raises(TypeError):
        copy_bounded(store,"source","dest",max_bytes=10)
    assert store.data["dest"]==b"original"

@pytest.mark.parametrize("changed",[b"ab",b"abcd"])
def test_plan_length_changes_fail_without_overwrite(changed):
    store=Storage(b"abc",changed)
    store.data["dest"]=b"original"
    with pytest.raises(ValueError):
        copy_checked(store,"source","dest",max_bytes=10)
    assert store.data["dest"]==b"original"

def test_exact_empty_and_create_only():
    store=Storage(b"")
    assert copy_bounded(store,"source","dest",max_bytes=0,expected_bytes=0,overwrite=False)=="dest"
    with pytest.raises(FileExistsError):
        copy_bounded(store,"source","dest",max_bytes=0,overwrite=False)

def test_async_authorizer_cannot_be_ignored():
    async def authorize(*args):
        return True
    store=Storage(b"abc")
    with pytest.raises(TypeError):
        copy_authorized(store,"source","dest",actor="user",authorize=authorize,max_bytes=10)
    assert store.opens==0

def test_denied_copy_does_not_open():
    store=Storage(b"abc")
    with pytest.raises(PermissionError):
        copy_authorized(store,"source","dest",actor="user",authorize=lambda *a:False,max_bytes=10)
    assert store.opens==0
