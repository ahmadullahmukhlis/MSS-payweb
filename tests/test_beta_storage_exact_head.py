import pytest
from pyweb.filesystem import Storage

def test_exact_head(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"abc")
    assert storage.read_head("a", 2, exact=True) == b"ab"
    assert storage.read_head("a", 5) == b"abc"
    with pytest.raises(ValueError):
        storage.read_head("a", 5, exact=True)
    with pytest.raises(ValueError):
        storage.read_head("a", 1, exact=1)
