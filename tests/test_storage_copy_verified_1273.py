import hashlib
import pytest
from pyweb.filesystem import Storage

def test_verified_copy_preserves_destination_on_mismatch(tmp_path):
    storage=Storage(tmp_path)
    storage.put("source",b"abc")
    storage.put("target",b"old")
    with pytest.raises(ValueError):storage.copy_verified("source","target","0"*64,overwrite=True)
    assert storage.get("target")==b"old"
    digest=hashlib.sha256(b"abc").hexdigest()
    assert storage.copy_verified("source","target",digest,overwrite=True)==3
    assert storage.get("target")==b"abc"
