import os
import pytest
from pyweb.filesystem import Storage

def test_get_rejects_nonregular_files(tmp_path):
    disk=Storage(tmp_path)
    disk.make_directory("dir")
    with pytest.raises(FileNotFoundError):disk.get("dir")
    if hasattr(os,"mkfifo"):
        os.mkfifo(tmp_path/"pipe")
        with pytest.raises(FileNotFoundError):disk.get("pipe")
    disk.put("regular",b"hello")
    assert disk.get("regular")==b"hello"
