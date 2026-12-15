import pytest
from pyweb.filesystem import Storage

def test_copy_budget_preserves_destination(tmp_path):
    disk=Storage(tmp_path)
    disk.put("source",b"hello")
    disk.put("destination",b"old")
    with pytest.raises(ValueError):disk.copy("source","destination",max_bytes=4)
    assert disk.get("destination")==b"old"
    assert disk.copy("source","destination",max_bytes=5)==5
    assert disk.get("destination")==b"hello"
    assert disk.files()==["destination","source"]
