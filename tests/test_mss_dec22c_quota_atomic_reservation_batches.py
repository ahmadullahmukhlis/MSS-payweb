from pyweb import filesystem_storage_quota as m
import pytest
def quota():return m.QuotaReservations(m.StorageQuota(100))

def test_reserve_batch():
    assert len(quota().reserve_batch([10,20]))==2

def test_commit_batch():
    assert _commit().used==15

def test_cancel_batch():
    assert _cancel()==2

def test_batch_scope():
    assert hasattr(quota().batch_scope([10]),'__enter__')

def test_reservation_size():
    assert _size()==10

def test_reservation_count():
    assert quota().reservation_count()==0

def test_require_available():
    assert quota().require_available(10)==90

def test_reservation_resize():
    assert _resize()==20

def test_reservation_split():
    assert _split()==2

def test_write_batch():
    assert quota().write_batch([10,20],lambda v:[5,10]).used==15

def _commit():
    q=quota();a,b=q.reserve_batch([10,20]);return q.commit_batch({a:5,b:10})
def _cancel():
    q=quota();return q.cancel_batch(q.reserve_batch([1,2]))
def _size():
    q=quota();return q.reservation_size(q.reserve(10))
def _resize():
    q=quota();return q.reservation_resize(q.reserve(10),20)
def _split():
    q=quota();return len(q.reservation_split(q.reserve(10),[4,6]))
def test_batch_failure_no_reservation():
    q=quota()
    with pytest.raises(ValueError):q.reserve_batch([50,60])
    assert q.pending()==0
