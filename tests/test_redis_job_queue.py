import os
import time
import uuid
from dataclasses import replace
import pytest
from pyweb.redis_job_queue import RedisQueue

@pytest.fixture
def queue():
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Set PYWEB_TEST_REDIS_URL to run Redis queue integration")
    redis=pytest.importorskip("redis")
    client=redis.Redis.from_url(url)
    q=RedisQueue(client,namespace="test-"+uuid.uuid4().hex,lease_seconds=1,max_attempts=2)
    q.register("mail",lambda payload,job:None)
    try:yield q
    finally:client.delete(*q.keys);client.close()

def test_delay_and_cancel(queue):
    id=queue.dispatch("mail",delay=30)
    assert queue.claim() is None
    assert queue.cancel(id)
    assert queue.status(id)["state"]=="cancelled"

def test_payload_and_ack(queue):
    id=queue.dispatch("mail",{"x":[1,None,"سلام"]})
    job=queue.claim()
    assert job.id==id and job.payload=={"x":[1,None,"سلام"]}
    assert queue.acknowledge(job)
    assert queue.status(id)["state"]=="completed"
    assert not queue.acknowledge(job)

def test_exclusive_claim(queue):
    queue.dispatch("mail")
    assert queue.claim() is not None
    assert queue.claim() is None

def test_wrong_token(queue):
    queue.dispatch("mail");job=queue.claim()
    assert not queue.acknowledge(replace(job,token="0"*64))
    assert queue.renew(job)

def test_retry_and_terminal(queue):
    id=queue.dispatch("mail")
    assert queue.fail(queue.claim())
    job=queue.claim()
    assert job.attempt==2 and queue.fail(job)
    assert queue.status(id)["state"]=="failed"
    with pytest.raises(PermissionError):queue.retry(id)
    assert queue.retry(id,confirmed=True)
    assert queue.claim().attempt==1

def test_lease_expiry_recovery(queue):
    id=queue.dispatch("mail");old=queue.claim()
    time.sleep(1.1)
    assert not queue.acknowledge(old)
    job=queue.claim()
    assert job.id==id and job.attempt==2
    assert not queue.renew(old)
    assert queue.acknowledge(job)

def test_expired_final_attempt(queue):
    id=queue.dispatch("mail");queue.fail(queue.claim());queue.claim()
    time.sleep(1.1)
    assert queue.recover()==1
    assert queue.status(id)["state"]=="failed"

def test_worker_and_private_status(queue):
    calls=[]
    queue.register("mail",lambda p,j:calls.append(p))
    id=queue.dispatch("mail",42)
    assert queue.work_once()=={"id":id,"outcome":"completed"}
    assert calls==[42] and set(queue.status(id))=={"name","state","attempts","maximum"}

def test_stats_and_bounded_purge(queue):
    ids=[queue.dispatch("mail") for _ in range(2)]
    for id in ids:queue.cancel(id)
    assert queue.stats()=={"pending":0,"running":0,"terminal":2,"total":2}
    assert queue.purge(older_than=0,limit=1,confirmed=True)==1
    assert queue.stats()["total"]==1

def test_validation_without_redis():
    q=RedisQueue(None,max_bytes=5)
    q.register("mail",lambda *a:None)
    for payload,delay in [("too long",0),(None,True),(float("nan"),0)]:
        with pytest.raises(ValueError):q.dispatch("mail",payload,delay)
    with pytest.raises(ValueError):RedisQueue(None,namespace="{bad}")
