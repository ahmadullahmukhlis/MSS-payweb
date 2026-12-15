import pytest
from pyweb.filesystem import Storage
def test_remove_empty_directory(tmp_path):
    disk=Storage(tmp_path)
    disk.make_directory("empty")
    disk.remove_directory("empty")
    assert disk.directories()==[]
    disk.put("full/file",b"x")
    with pytest.raises(OSError):disk.remove_directory("full")
    assert disk.exists("full/file")
    with pytest.raises(ValueError):disk.remove_directory("../outside")
