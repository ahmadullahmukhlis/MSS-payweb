import pytest
from pyweb.filesystem import Storage
from pyweb.storage_scoped_disk import ScopedDisk

@pytest.fixture
def disk(tmp_path):
    backend=Storage(tmp_path)
    backend.put("tenant/a",b"abc")
    backend.put("other/a",b"other")
    return backend,ScopedDisk(backend,"tenant",actor="u",authorize=lambda actor,action,key:key.startswith("tenant/"),read_only=False,max_bytes=32)
def test_get(disk):
    assert disk[1].get("a")==b"abc"
    with pytest.raises(ValueError): disk[1].get("../other/a")
def test_bounded(disk):
    with pytest.raises(ValueError): disk[1].get_bounded("a",max_bytes=2)
def test_put(disk):
    disk[1].put("b",b"new")
    assert disk[0].get("tenant/b")==b"new"
def test_stream(disk):
    disk[1].put_stream("b",[b"one",b"two"])
    assert disk[1].get("b")==b"onetwo"
    with pytest.raises(ValueError): disk[1].put_stream("c",[b"large"],max_bytes=2)
    assert not disk[0].exists("tenant/c")
def test_exists(disk):
    assert disk[1].exists("a") and not disk[1].exists("missing")
def test_metadata(disk):
    assert disk[1].metadata("a")["size"]==3
def test_delete(disk):
    disk[1].delete("a")
    assert not disk[0].exists("tenant/a") and disk[0].exists("other/a")
def test_chunks(disk):
    assert list(disk[1].iter_chunks("a",chunk_size=2))==[b"ab",b"c"]
def test_copy(disk):
    disk[1].copy("a","b")
    assert disk[1].get("b")==b"abc"
def test_subdisk(disk):
    sub=disk[1].subdisk("nested",read_only=False)
    sub.put("a",b"nested")
    assert disk[0].get("tenant/nested/a")==b"nested"
def test_read_only(disk):
    read=ScopedDisk(disk[0],"tenant",actor="u",authorize=lambda *a:True)
    with pytest.raises(PermissionError): read.subdisk("nested",read_only=False).put("a",b"x")
def test_denied(disk):
    blocked=ScopedDisk(disk[0],"tenant",actor="u",authorize=lambda *a:False)
    with pytest.raises(PermissionError): blocked.get("a")
