import hashlib,pytest
from pyweb.filesystem import Storage
from pyweb.storage_upload_digest_validation import put_verified

def test_atomic(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"old")
    expected=hashlib.sha256(b"new").hexdigest()
    with pytest.raises(ValueError):put_verified(disk,"a",[b"bad"],expected,max_bytes=10)
    assert disk.get("a")==b"old"
    assert put_verified(disk,"a",[b"new"],expected,max_bytes=10)==3
    assert disk.get("a")==b"new"
