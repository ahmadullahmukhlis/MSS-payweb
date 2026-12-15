import hashlib
import pytest
from pyweb.filesystem import Storage

def test_checksum_verification(tmp_path):
    storage=Storage(tmp_path)
    storage.put("data",b"abc")
    assert storage.matches_checksum("data",hashlib.sha256(b"abc").hexdigest().upper())
    assert not storage.matches_checksum("data","0"*64)
    with pytest.raises(ValueError):storage.matches_checksum("data","invalid")
