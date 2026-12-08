import hashlib,pytest
from pyweb.filesystem import Storage
from pyweb.storage_verified_cross_disk_transfer import transfer
def test_transfer(tmp_path):
    a,b=Storage(tmp_path/"a"),Storage(tmp_path/"b")
    a.put("file",b"new")
    b.put("target",b"old")
    with pytest.raises(ValueError):transfer(a,b,"file","target",expected_sha256="0"*64,max_bytes=10)
    assert b.get("target")==b"old"
    assert transfer(a,b,"file","target",expected_sha256=hashlib.sha256(b"new").hexdigest(),max_bytes=10)==3
    assert b.get("target")==b"new"
