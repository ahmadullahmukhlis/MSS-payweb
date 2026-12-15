import hashlib
import pytest
from pyweb.filesystem import Storage

def test_checksum_and_bounded_read(tmp_path):
    disk=Storage(tmp_path)
    disk.put("file",b"hello")
    assert disk.checksum("file")==hashlib.sha256(b"hello").hexdigest()
    assert disk.get_bounded("file",max_bytes=5)==b"hello"
    with pytest.raises(ValueError):disk.get_bounded("file",max_bytes=4)
    with pytest.raises(ValueError):disk.checksum("../file")
    disk.put("empty",b"")
    assert disk.get_bounded("empty",max_bytes=0)==b""
