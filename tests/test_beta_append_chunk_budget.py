import pytest
from pyweb.filesystem import Storage


def test_append_stream_limits_empty_chunks(tmp_path):
    storage = Storage(tmp_path)
    storage.put("data", b"old")
    with pytest.raises(ValueError, match="chunk count exceeded"):
        storage.append_stream("data", [b"", b"", b"x"], max_chunks=2)
    assert storage.get("data") == b"old"
    assert storage.append_stream("data", [b"x"], max_chunks=1) == 4
    assert storage.get("data") == b"oldx"
