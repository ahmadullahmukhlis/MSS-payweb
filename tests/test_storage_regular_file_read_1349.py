import os
import pytest
from pyweb.filesystem import Storage

def test_storage_rejects_nonregular_read(tmp_path):
    disk=Storage(tmp_path)
    disk.make_directory("directory")
    with pytest.raises(FileNotFoundError):disk.open_read("directory")
    if hasattr(os,"mkfifo"):
        os.mkfifo(tmp_path/"pipe")
        with pytest.raises(FileNotFoundError):disk.open_read("pipe")
    disk.put("file",b"ok")
    with disk.open_read("file") as stream:assert stream.read()==b"ok"
