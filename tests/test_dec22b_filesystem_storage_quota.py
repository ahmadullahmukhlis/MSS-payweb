import pytest
from pyweb.filesystem_storage_quota import *
def make():return QuotaReservations(StorageQuota(10))
def test_sizes():
    with pytest.raises(ValueError):quota_batch_sizes([0])
def test_reserve():
    m=make();assert len(quota_reserve_batch(m,[2,3]))==2 and m.pending()==5
def test_cancel():
    m=make();t=quota_reserve_batch(m,[1]);assert quota_cancel_batch(m,t)==t
def test_commit():
    m=make();a,b=quota_reserve_batch(m,[2,3])
    with pytest.raises(ValueError):quota_commit_batch(m,{a:1,b:4})
    assert m.pending()==5
    assert quota_commit_batch(m,{a:1,b:2}).used==3
def test_scope():
    m=make()
    with quota_batch_scope(m,[2]):assert m.pending()==2
    assert m.pending()==0
def test_write():assert quota_batch_write(make(),[2,3],lambda _: [1,2]).used==3
def test_size():
    m=make();t=m.reserve(3);assert quota_reservation_size(m,t)==3
def test_reduce():
    m=make();t=m.reserve(3);assert quota_reduce_reservation(m,t,1)==1 and m.pending()==1
def test_report():
    m=make();t=m.reserve(2);assert quota_reservation_report(m,[t])=={t:2}
def test_authorize():
    with pytest.raises(PermissionError):quota_authorized_reserve(make(),[1],actor=None,authorize=lambda *_:True)
