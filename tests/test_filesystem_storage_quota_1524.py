import pytest
from pyweb.filesystem_storage_quota import StorageQuota
def test_quota():
    q=StorageQuota(10,4)
    assert q.remaining==6
    assert q.allows(6)
    assert q.reserve(6).remaining==0
    assert q.release(2).used==2
    assert StorageQuota(1,2).exceeded
    with pytest.raises(ValueError): q.reserve(7)
    with pytest.raises(ValueError): q.release(5)
