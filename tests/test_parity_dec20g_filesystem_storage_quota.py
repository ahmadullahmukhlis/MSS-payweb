import pytest
from pyweb.filesystem_storage_quota import StorageQuota

def test_replace_quota():
    quota=StorageQuota(100,90)
    assert quota.replace(40,50).used==100
    assert quota.replace(40,10).used==60
    with pytest.raises(ValueError):quota.replace(20,40)
    with pytest.raises(ValueError):quota.replace(91,0)
