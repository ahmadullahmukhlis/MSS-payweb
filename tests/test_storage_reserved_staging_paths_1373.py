import pytest
from pyweb.filesystem import Storage

def test_reserved_upload_paths_are_not_public(tmp_path):
    disk=Storage(tmp_path)
    (tmp_path/".pyweb-upload-test").write_bytes(b"private")
    for name in (".pyweb-upload-test","nested/.pyweb-upload-other/file"):
        with pytest.raises(ValueError):disk.get(name)
        with pytest.raises(ValueError):disk.put(name,b"new")
    assert (tmp_path/".pyweb-upload-test").read_bytes()==b"private"
    disk.put("safe",b"ok")
    assert disk.get("safe")==b"ok"
