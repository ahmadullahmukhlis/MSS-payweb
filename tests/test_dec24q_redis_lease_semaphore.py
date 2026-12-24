"""Optional integration tests against a dedicated Redis test instance."""
import os
import time
from uuid import uuid4
import pytest
from pyweb.redis_lease_semaphore import RedisSemaphore

@pytest.fixture
def redis_client():
    url=os.environ.get("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Set PYWEB_TEST_REDIS_URL to a dedicated test Redis")
    redis=pytest.importorskip("redis")
    client=redis.Redis.from_url(url)
    try:
        client.ping()
        yield client
    finally:client.close()

@pytest.fixture
def semaphore(redis_client):
    value=RedisSemaphore(redis_client,uuid4().hex,namespace="pyweb_test",capacity=2,seconds=5)
    try:yield value
    finally:redis_client.delete(value.key)

def test_expiry_tracks_latest_live_permit(redis_client,semaphore):
    a=semaphore.require()
    b=semaphore.require()
    assert 0<redis_client.pttl(semaphore.key)<=5000
    assert semaphore.renew(a,seconds=20)
    assert 10000<redis_client.pttl(semaphore.key)<=20000
    assert semaphore.renew(b,seconds=1)
    assert 10000<redis_client.pttl(semaphore.key)<=20000
    assert semaphore.acquire() is None
    assert semaphore.active()==2

def test_count_repairs_persistent_legacy_key(redis_client,semaphore):
    a=semaphore.require()
    redis_client.persist(semaphore.key)
    assert redis_client.pttl(semaphore.key)==-1
    assert semaphore.active()==1
    assert 0<redis_client.pttl(semaphore.key)<=5000
    assert semaphore.release(a)
    assert not redis_client.exists(semaphore.key)

def test_dormant_key_disappears(redis_client,semaphore):
    token=semaphore.require()
    assert semaphore.renew(token,seconds=1)
    deadline=time.monotonic()+3
    while redis_client.exists(semaphore.key) and time.monotonic()<deadline:
        time.sleep(.05)
    assert not redis_client.exists(semaphore.key)
    assert not semaphore.renew(token)
