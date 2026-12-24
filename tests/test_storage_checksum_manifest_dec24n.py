from io import BytesIO
from hashlib import sha256
import pytest
from pyweb.storage_checksum_manifest import manifest,verify_inventory

class Storage:
    def __init__(self,rows):self.rows=rows;self.opens=[]
    def open_read(self,name):
        self.opens.append(name)
        if name not in self.rows:raise FileNotFoundError(name)
        return BytesIO(self.rows[name])

def metadata(value):return {"size":len(value),"sha256":sha256(value).hexdigest()}
def verify(store,expected,**options):
    return verify_inventory(store,expected,**{"actor":"admin","authorize":lambda *a:True,**options})

def test_mixed_inventory_and_exact_budget():
    store=Storage({"a":b"abc","b":b"new","empty":b""})
    expected={"a":metadata(b"abc"),"b":metadata(b"old"),"c":metadata(b"x"),"empty":metadata(b"")}
    assert verify(store,expected,max_bytes=6)=={"matched":("a","empty"),"changed":("b",),
        "missing":("c",),"bytes_read":6,"verified":False}
    assert verify(store,{"a":metadata(b"abc")},max_bytes=3)["verified"]
    with pytest.raises(ValueError):verify(store,expected,max_bytes=5)

def test_authorization_preflight():
    store=Storage({"a":b"a","b":b"b"})
    with pytest.raises(PermissionError):
        verify(store,{"a":metadata(b"a"),"b":metadata(b"b")},authorize=lambda actor,name:name=="a")
    assert store.opens==[]

def test_invalid_reader_rejected():
    class Bad(BytesIO):
        def read(self,size):return None
    class Broken:
        def open_read(self,name):return Bad()
    with pytest.raises(ValueError):manifest(Broken(),["a"])
    with pytest.raises(ValueError):verify(Broken(),{"a":metadata(b"")})
