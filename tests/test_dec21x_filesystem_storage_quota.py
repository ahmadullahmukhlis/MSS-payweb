import pytest
from pyweb.filesystem_storage_quota import *
def registry():return QuotaReservations(StorageQuota(10,2))
def test_pending():
    r=registry();r.reserve(3);assert r.pending()==3
def test_remaining():
    r=registry();r.reserve(3);assert r.remaining()==5
def test_reserve():
    with pytest.raises(ValueError):registry().reserve(9)
def test_commit():
    r=registry();t=r.reserve(3);assert r.commit(t,2).used==4
def test_cancel():
    r=registry();assert r.cancel(r.reserve(1)) and r.pending()==0
def test_release():assert registry().release(1).used==1
def test_resize():
    r=registry();r.reserve(3)
    with pytest.raises(ValueError):r.resize(4)
def test_scope():
    r=registry()
    with r.scope(3):assert r.pending()==3
    assert r.pending()==0
def test_write():assert registry().write(3,lambda _:2).used==4
def test_report():assert registry().report()["available"]==8
