import pytest
from pyweb.filesystem import Storage


def test_append_and_prepend_preserve_original_on_budget_failure(tmp_path):
    storage = Storage(tmp_path)
    storage.put("source", b"abc")
    with pytest.raises(ValueError, match="Storage byte limit exceeded"):
        storage.append("source", b"d", max_bytes=2)
    assert storage.get("source") == b"abc"
    with pytest.raises(ValueError, match="Storage byte limit exceeded"):
        storage.prepend("source", b"d", max_bytes=3)
    assert storage.get("source") == b"abc"
    assert storage.prepend("source", b"d", max_bytes=4) == 4
    assert storage.get("source") == b"dabc"
