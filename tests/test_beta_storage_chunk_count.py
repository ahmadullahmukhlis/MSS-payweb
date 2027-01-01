import pytest
from array import array
from pyweb.filesystem import Storage


def test_stream_limits_preserve_destination(tmp_path):
    storage = Storage(tmp_path)
    storage.put("data", b"old")
    with pytest.raises(ValueError, match="chunk count exceeded"):
        storage.put_stream("data", [b"", b"", b"x"], max_chunks=2)
    assert storage.get("data") == b"old"
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.put_stream("data", [memoryview(array("I", [1, 2]))], max_bytes=1)
    assert storage.get("data") == b"old"
    assert storage.put_stream("data", [b"a", b"b"], max_chunks=2) == 2
