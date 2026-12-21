import pytest
from pyweb.filesystem_storage_quota import StorageQuota

def test_utilization():
    assert StorageQuota(10,3).utilization()==.3
    assert StorageQuota(0).utilization() is None

def test_resize():
    assert StorageQuota(10,5).resize(4).exceeded

def test_reserve():
    assert StorageQuota(10,2).reserve_many([2,3]).used==7
    with pytest.raises(ValueError):
        StorageQuota(10).reserve_many([11])

def test_release():
    assert StorageQuota(10,5).release_many([1,2]).used==2

def test_replace():
    assert StorageQuota(10,8).replacement_batch([(4,2),(2,4)]).used==8
    with pytest.raises(ValueError):
        StorageQuota(10,3).replacement_batch([(4,0)])

def test_can():
    assert not StorageQuota(10,8).can_reserve_many([1,2])

def test_document():
    assert StorageQuota(10,3).as_dict()=={"limit":10,"used":3}

def test_load():
    assert StorageQuota.from_dict({"limit":5,"used":2})==StorageQuota(5,2)

def test_report():
    assert StorageQuota(10,11).report()["exceeded"]

def test_plan():
    assert StorageQuota(10,5).admission_plan([3,4,2])=={"accepted":(0,2),"rejected":(1,),"remaining":0}
