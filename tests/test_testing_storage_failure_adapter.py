import pytest
from pyweb.filesystem import Storage
from pyweb.testing_storage_failure_adapter import FailingStorage

def test_failure(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"old")
    fake=FailingStorage(disk,operations=["put"])
    with pytest.raises(OSError):fake.put("a",b"new")
    assert fake.get("a")==b"old"
