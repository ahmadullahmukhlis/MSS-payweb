import pytest
from pyweb.filesystem_storage_quota import StorageQuota,TimedQuotaReservations
@pytest.fixture
def q():
    now=[0]
    return TimedQuotaReservations(StorageQuota(100),clock=lambda:now[0]),now

def test_reserve_timed_batch(q):
    m,now=q
    keys=m.reserve_timed_batch([2,3],ttl=5)
    now[0]=5
    assert m.prune_expired()==keys

def test_renew_batch(q):
    m,now=q
    keys=m.reserve_timed_batch([2,3],ttl=5)
    assert m.renew_batch(keys,20)==20

def test_active_tokens(q):
    m,now=q
    k=m.reserve(2,ttl=1)
    now[0]=2
    assert m.active_tokens()==()

def test_lease_details(q):
    m,now=q
    k=m.reserve(2,ttl=5)
    assert m.lease_details(k)=={'size':2,'deadline':5,'remaining':5}

def test_expiring_tokens(q):
    m,now=q
    k=m.reserve(2,ttl=5)
    m.reserve(3,ttl=10)
    assert m.expiring_tokens(5)==(k,)

def test_cancel_expiring(q):
    m,now=q
    k=m.reserve(2,ttl=5)
    assert m.cancel_expiring(5)==(k,) and m.pending()==0

def test_lease_scope(q):
    m,now=q
    with m.lease_scope(2,ttl=5) as k:assert m.reservation_size(k)==2
    assert m.pending()==0

def test_timed_batch_scope(q):
    m,now=q
    with m.timed_batch_scope([2,3],ttl=5):assert m.pending()==5
    assert m.pending()==0

def test_write_timed(q):
    m,now=q
    assert m.write_timed(5,lambda n:3,ttl=2).used==3

def test_lease_status(q):
    m,now=q
    m.reserve(2,ttl=5)
    assert m.lease_status()['active_leases']==1 and m.lease_status()['next_expiry']==5
