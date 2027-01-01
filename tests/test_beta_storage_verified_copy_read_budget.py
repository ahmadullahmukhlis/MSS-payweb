import hashlib
import io
import pytest
from pyweb.filesystem import Storage


def test_verified_copy_limits_physical_read_size(tmp_path, monkeypatch):
    storage = Storage(tmp_path)
    sizes = []
    class Reader(io.BytesIO):
        def read(self, size=-1):
            sizes.append(size)
            return super().read(size)
    monkeypatch.setattr(storage, "open_read", lambda name: Reader(b"x" * 100))
    checksum = hashlib.sha256(b"x" * 100).hexdigest()
    with pytest.raises(ValueError, match="Storage size mismatch"):
        storage.copy_verified("source", "destination", checksum, expected_size=2)
    assert sizes == [3]
    assert not storage.exists("destination")
