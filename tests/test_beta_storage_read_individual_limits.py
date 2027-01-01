import pytest
from pyweb.filesystem import Storage


def test_get_many_per_file_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"cd")
    assert storage.get_many(["a", "b"], max_bytes=4, max_file_bytes=2) == {"a": b"ab", "b": b"cd"}
    with pytest.raises(ValueError):
        storage.get_many(["a", "b"], max_bytes=4, max_file_bytes=1)
    with pytest.raises(ValueError):
        storage.get_many(["a", "b"], max_bytes=3, max_file_bytes=2)
    with pytest.raises(ValueError):
        storage.get_many([], max_bytes=4, max_file_bytes=True)
    assert storage.get_many([], max_bytes=0, max_file_bytes=0) == {}
