import pytest
from pyweb.filesystem import Storage

def test_exact_range(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"abcdef")
    assert storage.read_range("a", 2, 3, exact=True) == b"cde"
    assert storage.read_range("a", 5, 3) == b"f"
    with pytest.raises(ValueError):
        storage.read_range("a", 5, 3, exact=True)
    with pytest.raises(ValueError):
        storage.read_range("a", 0, 1, exact=1)
    assert storage.read_range("a", 6, 0, exact=True) == b""
