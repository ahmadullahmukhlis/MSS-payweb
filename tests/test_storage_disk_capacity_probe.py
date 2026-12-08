from pyweb.filesystem import Storage
from pyweb.storage_disk_capacity_probe import capacity

def test_capacity(tmp_path):
    disk=Storage(tmp_path)
    result=capacity(disk)
    assert result["ready"] and result["total"]>=result["free"]
    assert not capacity(disk,minimum_free_bytes=result["total"]+1)["ready"]
