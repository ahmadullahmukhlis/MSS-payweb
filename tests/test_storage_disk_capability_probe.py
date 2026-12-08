from pyweb.filesystem import Storage
from pyweb.storage_disk_capability_probe import verify_storage
def test_probe(tmp_path):
    disk=Storage(tmp_path)
    result=verify_storage(disk)
    assert result["bytes"]>0 and len(result["sha256"])==64
    assert not list(tmp_path.iterdir())
