import pytest
from pyweb.filesystem import Storage

def test_move_no_clobber(tmp_path):
    disk=Storage(tmp_path)
    disk.put("source",b"new")
    disk.put("destination",b"old")
    with pytest.raises(FileExistsError):disk.move("source","destination",overwrite=False)
    assert disk.get("source")==b"new"
    assert disk.get("destination")==b"old"
    disk.move("source","nested/file",overwrite=False)
    assert not disk.exists("source")
    assert disk.get("nested/file")==b"new"
