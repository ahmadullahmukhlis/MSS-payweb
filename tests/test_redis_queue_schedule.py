from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_schedule import ScheduleChange as C,pending_schedule,review_schedule,apply_schedule

A="a"*32
B="b"*32
ROWS=[C(A,100,200),C(B,200,100)]
def setup():
    c=Mock();c.eval.return_value=1
    return c,RedisQueue(c)

def test_scores():
    c,q=setup();c.eval.return_value=[100,-1]
    assert pending_schedule(q,[A,B])=={A:100,B:None}

def test_review_order_canonical():
    c,q=setup()
    assert review_schedule(q,ROWS)==review_schedule(q,list(reversed(ROWS)))
    assert c.eval.call_args.args[4]=="preview"

def test_apply_review():
    c,q=setup()
    digest=review_schedule(q,ROWS)["digest"]
    assert apply_schedule(q,ROWS,digest=digest,confirmed=True)
    assert c.eval.call_args.args[4:]==("apply",A,100,200,B,200,100)

def test_conflict():
    c,q=setup();digest=review_schedule(q,ROWS)["digest"]
    c.eval.return_value=0
    assert not apply_schedule(q,ROWS,digest=digest,confirmed=True)

def test_confirmation():
    c,q=setup()
    with pytest.raises(PermissionError):apply_schedule(q,ROWS,digest="",confirmed=1)
    c.eval.assert_not_called()

def test_digest_binds_queue():
    c,q=setup();digest=review_schedule(q,ROWS)["digest"]
    with pytest.raises(ValueError):apply_schedule(RedisQueue(c,"other"),ROWS,digest=digest,confirmed=True)

def test_budget():
    c,q=setup()
    with pytest.raises(ValueError):review_schedule(q,ROWS,maximum_total=199)
    with pytest.raises(ValueError):review_schedule(q,ROWS,maximum_shift=99)
    c.eval.assert_not_called()

def test_duplicate():
    c,q=setup()
    with pytest.raises(ValueError):review_schedule(q,[ROWS[0],ROWS[0]])
    c.eval.assert_not_called()

def test_invalid_backend():
    c,q=setup();c.eval.return_value=True
    with pytest.raises(RuntimeError):review_schedule(q,ROWS)

def test_live_reschedule():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis required")
    redis=pytest.importorskip("redis")
    client=redis.Redis.from_url(url);q=RedisQueue(client,namespace="test-"+uuid.uuid4().hex)
    q.register("mail",lambda *a:None)
    try:
        a,b=[q.dispatch("mail",delay=60) for _ in range(2)]
        scores=pending_schedule(q,[a,b])
        rows=[C(a,scores[a],scores[a]-120000),C(b,scores[b],scores[b]-120000)]
        digest=review_schedule(q,rows)["digest"]
        q.cancel(b)
        assert not apply_schedule(q,rows,digest=digest,confirmed=True)
        assert pending_schedule(q,[a])[a]==scores[a]
        rows=rows[:1];digest=review_schedule(q,rows)["digest"]
        assert apply_schedule(q,rows,digest=digest,confirmed=True)
        assert q.claim().id==a
    finally:client.delete(*q.keys);client.close()
