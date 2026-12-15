from pyweb.filesystem import Storage
import pytest

def test_make_directory(tmp_path):
    disk=Storage(tmp_path)
    disk.make_directory("a/b")
    disk.make_directory("a/b")
    assert disk.directories(recursive=True)==["a","a/b"]
    with pytest.raises(ValueError):disk.make_directory("../escape")
    with pytest.raises(FileNotFoundError):disk.make_directory("missing/child",parents=False)
