import pytest
from pyweb.filesystem import Storage


def test_exact_slice_copy(tmp_path):
    storage = Storage(tmp_path)
    storage.put("src", b"abcdef")
    assert storage.copy_slice("src", "out", 2, 2, exact=True) == 2
    assert storage.get("out") == b"cd"
    with pytest.raises(ValueError, match="shorter"):
        storage.copy_slice("src", "out", 5, 2, exact=True, overwrite=True)
    assert storage.get("out") == b"cd"
    assert storage.copy_slice("src", "out", 5, 2, overwrite=True) == 1
    assert storage.get("out") == b"f"
    with pytest.raises(ValueError):
        storage.copy_slice("src", "out", 0, 1, exact=1)
