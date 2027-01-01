import pytest
from pyweb.filesystem import Storage


def test_read_ranges(tmp_path):
    storage = Storage(tmp_path)
    storage.put("data", b"abcdef")
    assert storage.read_ranges("data", [(3, 2), (0, 1), (5, 3)], max_bytes=6) == (b"de", b"a", b"f")
    with pytest.raises(ValueError):
        storage.read_ranges("data", [(0, 3), (2, 3)], max_bytes=5)
    with pytest.raises(ValueError):
        storage.read_ranges("data", [(True, 1)])
    assert storage.read_ranges("data", []) == ()
