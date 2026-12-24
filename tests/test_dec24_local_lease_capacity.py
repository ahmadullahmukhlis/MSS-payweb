from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.cache_lease_ownership import LocalLeaseStore

NOW=datetime(2026,1,1,tzinfo=timezone.utc)
TTL=timedelta(seconds=10)

def test_capacity_and_expiration_reclaim():
    store=LocalLeaseStore(maximum=1)
    lease=store.acquire("a",NOW,TTL)
    assert lease is not None
    assert store.acquire("b",NOW,TTL) is None
    assert store.acquire("b",NOW+TTL,TTL) is not None
    assert not store.release("a",lease.token)
    assert store.capacity_report(NOW+TTL)=={"active":1,"maximum":1,"remaining":0}

def test_batch_capacity_is_all_or_nothing():
    store=LocalLeaseStore(maximum=2)
    assert store.acquire("a",NOW,TTL)
    assert store.acquire_many(["b","c"],NOW,TTL) is None
    assert not store.active("b",NOW)
    assert store.acquire_many(["b"],NOW,TTL)

def test_expired_keys_replaced_in_batch():
    store=LocalLeaseStore(maximum=2)
    assert store.acquire_many(["a","b"],NOW,TTL)
    assert store.acquire_many(["b","c"],NOW+TTL,TTL)
    assert set(store.inventory(NOW+TTL))=={"b","c"}

def test_threaded_capacity_admission():
    store=LocalLeaseStore(maximum=3)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda i:store.acquire(str(i),NOW,TTL),range(30)))
    assert sum(v is not None for v in results)==3

@pytest.mark.parametrize("maximum",[True,0,100001])
def test_invalid_capacity(maximum):
    with pytest.raises(ValueError):
        LocalLeaseStore(maximum=maximum)

def test_invalid_key_and_clock():
    store=LocalLeaseStore()
    with pytest.raises(ValueError):
        store.acquire_many([[]],NOW,TTL)
    with pytest.raises(ValueError):
        store.acquire("x",None,TTL)
