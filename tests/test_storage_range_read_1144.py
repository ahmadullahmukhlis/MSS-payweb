import pytest
from pyweb.filesystem import Storage
def test_read_range(tmp_path):
    disk=Storage(tmp_path)
    disk.put("file",b"abcdef")
    assert disk.read_range("file",2,3)==b"cde"
    assert disk.read_range("file",5,5)==b"f"
    assert disk.read_range("file",10,1)==b""
    with pytest.raises(ValueError):disk.read_range("file",True,1)
    with pytest.raises(ValueError):disk.read_range("../file",0,1)
