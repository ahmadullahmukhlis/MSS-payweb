import io
import pytest
from pyweb.filesystem import Storage


def test_line_read_size_respects_remaining_budget(tmp_path, monkeypatch):
    storage = Storage(tmp_path)
    sizes = []
    class Reader(io.BytesIO):
        def readline(self, size=-1):
            sizes.append(size)
            return super().readline(size)
    monkeypatch.setattr(storage, "open_read", lambda name: Reader(b"a\n" + b"x" * 100))
    with pytest.raises(ValueError, match="Storage file byte budget exceeded"):
        list(storage.iter_lines("example", max_line_bytes=1000, max_file_bytes=3))
    assert sizes == [4, 2]
