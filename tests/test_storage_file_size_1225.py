import pytest
from pyweb.filesystem import Storage

def test_storage_size(tmp_path):
    storage=Storage(tmp_path)
    storage.put("a",b"123")
    assert storage.size("a")==3
    storage.put("a",b"")
    assert storage.size("a")==0
    with pytest.raises(FileNotFoundError):storage.size("missing")
