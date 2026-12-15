import pytest
from pyweb.filesystem import Storage

def test_shallow_listing(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"a")
    disk.put("folder/b",b"b")
    disk.put("folder/nested/c",b"c")
    assert disk.files(recursive=False)==["a"]
    assert disk.files("folder",recursive=False)==["folder/b"]
    assert disk.files("folder")==["folder/b","folder/nested/c"]
    with pytest.raises(ValueError):disk.files(recursive=1)
