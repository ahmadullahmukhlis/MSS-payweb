import pytest
from pyweb.filesystem import Storage


def test_text_batch_budgets(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", "é".encode())
    storage.put("b", b"ok")
    assert storage.get_text_many(["a", "b"], max_bytes=4, max_file_bytes=2) == {"a": "é", "b": "ok"}
    with pytest.raises(ValueError):
        storage.get_text_many(["a", "b"], max_bytes=4, max_file_bytes=1)
    with pytest.raises(ValueError):
        storage.get_text_many(["a", "b"], max_bytes=3)
    with pytest.raises(ValueError):
        storage.get_text_many([], max_bytes=0, max_file_bytes=True)
