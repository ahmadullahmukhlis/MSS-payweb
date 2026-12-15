import pytest
from pyweb.filesystem import Storage
def test_chunk_reader(tmp_path):
    storage=Storage(tmp_path)
    storage.put("file",b"abcde")
    assert list(storage.iter_chunks("file",chunk_size=2))==[b"ab",b"cd",b"e"]
    with pytest.raises(ValueError):list(storage.iter_chunks("file",chunk_size=0))
    iterator=storage.iter_chunks("file",chunk_size=1)
    assert next(iterator)==b"a"
    iterator.close()
