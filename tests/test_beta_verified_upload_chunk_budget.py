import hashlib
from array import array
import pytest
from pyweb.filesystem import Storage


def test_verified_upload_budgets(tmp_path):
    storage = Storage(tmp_path)
    storage.put("file", b"old")
    checksum = hashlib.sha256(b"x").hexdigest()
    with pytest.raises(ValueError, match="chunk count exceeded"):
        storage.put_verified("file", [b"", b"", b"x"], checksum, max_bytes=1, max_chunks=2, overwrite=True)
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.put_verified("file", [memoryview(array("I", [1, 2]))], checksum, max_bytes=1, overwrite=True)
    assert storage.get("file") == b"old"
    assert storage.put_verified("file", [b"x"], checksum, max_bytes=1, max_chunks=1, overwrite=True) == 1
