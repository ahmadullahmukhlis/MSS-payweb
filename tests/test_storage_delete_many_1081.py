import pytest
from pyweb.filesystem import Storage

def test_delete_many_preflights_all_paths(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"a");disk.put("b",b"b")
    with pytest.raises(ValueError):disk.delete_many(["a","../escape"])
    assert disk.exists("a")
    assert disk.delete_many(["a","b","missing"])==2
    assert disk.files()==[]
