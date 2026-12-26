import hashlib
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_streaming_content_store import StreamingContentStore

def digest(raw):return hashlib.sha256(raw).hexdigest()

def test_trusted_read_chunk_budget(tmp_path):
    s=StreamingContentStore(Storage(tmp_path),max_chunks=1)
    raw=b"x"*131073
    d=s.put([raw])["digest"]
    assert s.verify(d)["bytes"]==len(raw)
    assert not s.put([raw])["created"]
    with pytest.raises(ValueError):s.put([b"x",b"y"])

def test_copy_trusted_chunks(tmp_path):
    a=StreamingContentStore(Storage(tmp_path/"a"))
    b=StreamingContentStore(Storage(tmp_path/"b"),max_chunks=1)
    raw=b"x"*131073;d=a.put([raw])["digest"]
    assert a.copy_to(d,b)["created"] and b.verify(d)["bytes"]==len(raw)

@pytest.fixture
def stores(tmp_path):
    return StreamingContentStore(Storage(tmp_path/"a")),StreamingContentStore(Storage(tmp_path/"b"),prefix="other")

def test_manifest_report(stores):
    a,b=stores;k=a.put([b"abc"])["digest"];missing=digest(b"xx")
    assert a.manifest_report({k:3,missing:2})=={"objects":2,"bytes":5,"missing":(missing,),"missing_bytes":2}

def test_manifest_size_mismatch(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    with pytest.raises(ValueError):a.manifest_report({k:2})

def test_copy_manifest(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    assert a.manifest_copy({k:3},b)[k]["path"]==b.path(k)
    assert not a.manifest_copy({k:3},b)[k]["created"]

def test_missing_preflight(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    with pytest.raises(FileNotFoundError):a.manifest_copy({k:3,digest(b"x"):1},b)
    assert not b.exists(k)

def test_batch_budget(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    with pytest.raises(ValueError):a.manifest_copy({k:3},b,max_total=2)
    assert not b.exists(k)

def test_denial_before_read(stores):
    a,b=stores
    a.disk.open_read=lambda *a:pytest.fail("Unauthorized read")
    with pytest.raises(PermissionError):a.manifest_copy_authorized({digest(b"x"):1},b,actor="a",authorize=lambda a,op,k:op=="read")

def test_corruption_not_missing(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    a.disk.put(a.path(k),b"xyz")
    with pytest.raises(ValueError):a.exists(k)

def test_verified_chunks(stores):
    a,b=stores;k=a.put([b"abc"])["digest"]
    with a.chunks_verified(k,chunk_size=2) as (chunks,meta):
        assert list(chunks)==[b"ab",b"c"] and meta["bytes"]==3
