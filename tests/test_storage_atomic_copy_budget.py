import pytest
from pyweb.filesystem import Storage
from pyweb.storage_atomic_copy_budget import copy_bounded

def test_copy(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"hello")
    disk.put("b",b"old")
    with pytest.raises(ValueError):copy_bounded(disk,"a","b",max_bytes=4)
    assert disk.get("b")==b"old"
    assert copy_bounded(disk,"a","b",max_bytes=5)==5
    assert disk.get("b")==b"hello"
