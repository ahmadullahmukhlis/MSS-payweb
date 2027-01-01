import pytest
from pyweb.filesystem import Storage


def test_chunk_iterator_enforces_total_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("source", b"abcde")
    assert list(storage.iter_chunks("source", chunk_size=2, max_bytes=5)) == [b"ab", b"cd", b"e"]
    with pytest.raises(ValueError, match="Storage byte limit exceeded"):
        list(storage.iter_chunks("source", chunk_size=2, max_bytes=4))
    with pytest.raises(ValueError):
        list(storage.iter_chunks("source", max_bytes=-1))
