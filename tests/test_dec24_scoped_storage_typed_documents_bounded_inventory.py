import hashlib
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_scoped_disk import ScopedDisk

@pytest.fixture
def disk(tmp_path):
    return ScopedDisk(Storage(tmp_path),"tenant",actor=1,authorize=lambda *a:True,
                      read_only=False,max_bytes=100)

def test_unicode_text_and_budget(disk):
    disk.put_text("text","é")
    assert disk.get_text("text")=="é"
    with pytest.raises(ValueError):disk.put_text("text","é",max_bytes=1)
    assert disk.get_text("text")=="é"
    with pytest.raises(ValueError):disk.get_text("text",max_bytes=1)

def test_typed_documents_and_strict_decode(disk):
    disk.put_json("doc",{"n":1})
    assert disk.get_object("doc")=={"n":1}
    disk.put_json("array",[1,2])
    assert disk.get_array("array")==[1,2]
    with pytest.raises(ValueError):disk.get_array("doc")
    with pytest.raises(ValueError):disk.get_object("array")
    with pytest.raises(ValueError):disk.put_json("doc",{1:"invalid"})
    disk.put("bad",b'{"x":1,"x":2}')
    with pytest.raises(ValueError):disk.get_json("bad")

def test_inventory_and_shared_byte_ceiling(disk):
    disk.put("a",b"abc")
    disk.put("b",b"de")
    assert disk.exists_many(["b","missing","a"])=={"b":True,"missing":False,"a":True}
    assert list(disk.metadata_many(["b","a"]))==["b","a"]
    assert disk.get_many(["b","a"],max_bytes=5)=={"b":b"de","a":b"abc"}
    with pytest.raises(ValueError):disk.get_many(["a","b"],max_bytes=4)
    assert disk.checksum("a")==hashlib.sha256(b"abc").hexdigest()

def test_all_authorizations_before_io(tmp_path):
    class Disk(Storage):
        def exists(self,name):pytest.fail("backing disk touched")
    scoped=ScopedDisk(Disk(tmp_path),"tenant",actor=1,
                      authorize=lambda a,op,key:key!="tenant/b")
    with pytest.raises(PermissionError):scoped.exists_many(["a","b"])
    with pytest.raises(ValueError):scoped.exists_many(["a","../escape"])
    with pytest.raises(PermissionError):scoped.put_text("a","text")
    with pytest.raises(PermissionError):scoped.put_json("a",{"n":1})
