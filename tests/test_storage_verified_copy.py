import hashlib,pytest
from pyweb.filesystem import Storage
from pyweb.storage_verified_copy import verified_copy

def test_copy(tmp_path):
    s=Storage(tmp_path)
    s.put("a",b"abc")
    s.put("b",b"old")
    with pytest.raises(ValueError):verified_copy(s,"a","b","bad")
    assert s.get("b")==b"old"
    assert verified_copy(s,"a","b",hashlib.sha256(b"abc").hexdigest())==3
