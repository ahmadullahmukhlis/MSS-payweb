import hashlib
import pytest
from pyweb.filesystem import Storage


def test_verified_write_preserves_destination_on_size_mismatch(tmp_path):
    storage = Storage(tmp_path)
    storage.put("upload", b"old")
    data = b"abc"
    checksum = hashlib.sha256(data).hexdigest()
    for size in (2, 4):
        with pytest.raises(ValueError, match="Storage size mismatch"):
            storage.put_verified("upload", [data], checksum, max_bytes=10,
                                 expected_size=size, overwrite=True)
        assert storage.get_bounded("upload", max_bytes=10) == b"old"
    assert storage.put_verified("upload", [b"a", b"bc"], checksum,
                                max_bytes=10, expected_size=3, overwrite=True) == 3
    assert storage.get_bounded("upload", max_bytes=10) == data
