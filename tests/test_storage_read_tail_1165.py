import pytest
from pyweb.filesystem import Storage

def test_storage_tail(tmp_path):
    disk=Storage(tmp_path)
    disk.put("log",b"abcdef")
    assert disk.read_tail("log",2)==b"ef"
    assert disk.read_tail("log",20)==b"abcdef"
    assert disk.read_tail("log",0)==b""
    with pytest.raises(ValueError):disk.read_tail("log",-1)
