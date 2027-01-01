import io
import pytest
from pyweb.filesystem import Storage


def test_copy_enforces_read_budget(tmp_path, monkeypatch):
    storage = Storage(tmp_path)
    sizes = []
    class Reader(io.BytesIO):
        def read(self, size=-1):
            sizes.append(size)
            return super().read(size)
    monkeypatch.setattr(storage, "open_read", lambda name: Reader(b"abcdef"))
    with pytest.raises(ValueError, match="Storage byte limit exceeded"):
        storage.copy("source", "destination", max_bytes=2)
    assert sizes == [3]
    assert not storage.exists("destination")
