import pytest
from pyweb.filesystem import Storage

def test_read_heads(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"abcdef")
    storage.put("b", b"x")
    assert storage.read_heads(["a", "b"], 2, max_bytes=4) == {"a": b"ab", "b": b"x"}
    with pytest.raises(ValueError):
        storage.read_heads(["a", "b"], 2, max_bytes=3)
    with pytest.raises(ValueError):
        storage.read_heads([], True)
    assert storage.read_heads([], 0, max_bytes=0) == {}
