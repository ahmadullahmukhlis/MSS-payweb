import hashlib
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_streaming_content_store import StreamingContentStore

def digest(data):return hashlib.sha256(data).hexdigest()

@pytest.fixture
def store(tmp_path):return StreamingContentStore(Storage(tmp_path),max_bytes=10)

def test_streaming_put(store):
    meta=store.put(iter([b"ab",b"cd"]))
    assert meta["digest"]==digest(b"abcd") and meta["bytes"]==4 and meta["created"]

def test_deduplicate(store):
    store.put([b"a"]);assert not store.put([b"a"])["created"]

def test_corrupt_existing(store):
    d=digest(b"a");store.disk.put(store.path(d),b"b")
    with pytest.raises(ValueError,match="digest"):store.put([b"a"])
    assert store.disk.get(store.path(d))==b"b"

def test_expected_digest(store):
    with pytest.raises(ValueError,match="digest"):store.put([b"a"],expected=digest(b"b"))
    assert not store.disk.exists(store.path(digest(b"a")))

def test_size(store):
    with pytest.raises(ValueError):store.put([b"a"],size=2)

def test_budget(store):
    with pytest.raises(ValueError):store.put([b"12345678901"])

def test_verified_snapshot(store):
    d=store.put([b"ab"])["digest"]
    with store.open_verified(d) as (f,m):
        store.disk.put(store.path(d),b"xx")
        assert f.read()==b"ab"
    assert f.closed

def test_copy(store,tmp_path):
    target=StreamingContentStore(Storage(tmp_path/"target"))
    d=store.put([b"ab"])["digest"]
    assert store.copy_to(d,target)["digest"]==d
    assert target.verify(d)["bytes"]==2

def test_authorization(store):
    def chunks():
        pytest.fail("Unauthorized read");yield b"a"
    with pytest.raises(PermissionError):store.put_authorized(chunks(),actor="a",authorize=lambda *a:False,expected=digest(b"a"))
    with pytest.raises(PermissionError):
        with store.read_authorized(digest(b"a"),actor="a",authorize=lambda *a:False):pass

def test_chunk_budget_and_cleanup(tmp_path):
    s=StreamingContentStore(Storage(tmp_path),max_chunks=1)
    closed=[]
    def chunks():
        try:yield b"a";yield b"b"
        finally:closed.append(True)
    with pytest.raises(ValueError):s.put(chunks())
    assert closed==[True]
