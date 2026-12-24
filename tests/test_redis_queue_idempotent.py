from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_idempotent import dispatch_idempotent,SubmissionConflict

def setup(**options):
    c=Mock()
    c.eval.return_value=1
    q=RedisQueue(c,**options)
    q.register("mail",lambda *a:None)
    return c,q

def test_created_receipt():
    c,q=setup()
    r=dispatch_idempotent(q,"mail",{"x":1},key="tenant:42:submission")
    assert r.created and len(r.id)==32
    assert c.eval.call_args.args[1:4]==(2,*q.keys[:2])

def test_replay_stable_identity():
    c,q=setup()
    a=dispatch_idempotent(q,"mail",key="one")
    c.eval.return_value=2
    b=dispatch_idempotent(q,"mail",key="one")
    assert a.id==b.id and not b.created

def test_canonical_payload_order():
    c,q=setup()
    dispatch_idempotent(q,"mail",{"a":1,"b":2},key="one")
    before=c.eval.call_args.args
    dispatch_idempotent(q,"mail",{"b":2,"a":1},key="one")
    assert before==c.eval.call_args.args

def test_delay_and_payload_bind_digest():
    c,q=setup()
    dispatch_idempotent(q,"mail",1,key="one")
    before=c.eval.call_args.args[5]
    dispatch_idempotent(q,"mail",1,key="one",delay=1)
    assert before!=c.eval.call_args.args[5]
    dispatch_idempotent(q,"mail",True,key="one")
    assert before!=c.eval.call_args.args[5]

def test_conflict():
    c,q=setup();c.eval.return_value=0
    with pytest.raises(SubmissionConflict):dispatch_idempotent(q,"mail",key="one")

def test_bad_key_no_backend():
    c,q=setup()
    for key in ("","a\x00b","x"*513):
        with pytest.raises(ValueError):dispatch_idempotent(q,"mail",key=key)
    c.eval.assert_not_called()

def test_payload_admission():
    c,q=setup(max_bytes=20)
    cyclic=[];cyclic.append(cyclic)
    for value in (float("nan"),{1:"x"},("x",),cyclic,"x"*21):
        with pytest.raises(ValueError):dispatch_idempotent(q,"mail",value,key="one")
    c.eval.assert_not_called()

def test_unknown_handler_and_delay():
    c,q=setup()
    with pytest.raises(ValueError):dispatch_idempotent(q,"unknown",key="one")
    with pytest.raises(ValueError):dispatch_idempotent(q,"mail",key="one",delay=True)
    c.eval.assert_not_called()

def test_invalid_backend_result():
    c,q=setup();c.eval.return_value=True
    with pytest.raises(RuntimeError):dispatch_idempotent(q,"mail",key="one")

def test_live_redis_replay():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis integration URL required")
    redis=pytest.importorskip("redis")
    client=redis.Redis.from_url(url)
    q=RedisQueue(client,namespace="test-"+uuid.uuid4().hex)
    q.register("mail",lambda *a:None)
    try:
        first=dispatch_idempotent(q,"mail",{"x":1},key="one")
        assert not dispatch_idempotent(q,"mail",{"x":1},key="one").created
        with pytest.raises(SubmissionConflict):dispatch_idempotent(q,"mail",{"x":2},key="one")
        job=q.claim()
        assert job.id==first.id and q.acknowledge(job)
        assert not dispatch_idempotent(q,"mail",{"x":1},key="one").created
        assert q.claim() is None
    finally:client.delete(*q.keys);client.close()
