import hashlib
import pytest
from pyweb.filesystem import Storage


def test_verified_copy_checks_size_and_preserves_destination(tmp_path):
    storage = Storage(tmp_path)
    storage.put("source", b"abc")
    storage.put("destination", b"old")
    checksum = hashlib.sha256(b"abc").hexdigest()
    for size in (2, 4):
        with pytest.raises(ValueError, match="Storage size mismatch"):
            storage.copy_verified("source", "destination", checksum, expected_size=size, overwrite=True)
        assert storage.get("destination") == b"old"
    assert storage.copy_verified("source", "destination", checksum, expected_size=3, overwrite=True) == 3
    assert storage.get("destination") == b"abc"
