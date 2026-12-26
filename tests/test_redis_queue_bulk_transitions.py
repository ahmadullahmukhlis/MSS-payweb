from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_bulk_transitions import JobTransition as T,review_transitions,apply_transitions

A="a"*32;B="b"*32
ROWS=[T(A,"cancel",0),T(B,"retry",2,10)]

def setup():
    c=Mock();c.eval.return_value=1
    return c,RedisQueue(c)

def test_review_counts():
    c,q=setup()
    result=review_transitions(q,ROWS)
    assert result["ready"] and result["cancel"]==result["retry"]==1
    assert c.eval.call_args.args[6]=="preview"

def test_canonical_digest():
    c,q=setup()
    assert review_transitions(q,ROWS)==review_transitions(q,ROWS[::-1])

def test_confirmed_apply():
    c,q=setup()
    assert apply_transitions(q,ROWS,digest=review_transitions(q,ROWS)["digest"],confirmed=True)
    assert c.eval.call_args.args[6:]==("apply",A,"cancel",0,0,B,"retry",2,10000)

def test_conflict():
    c,q=setup();d=review_transitions(q,ROWS)["digest"]
    c.eval.return_value=0
    assert not apply_transitions(q,ROWS,digest=d,confirmed=True)

def test_confirmation_before_backend():
    c,q=setup()
    with pytest.raises(PermissionError):apply_transitions(q,ROWS,digest="",confirmed=1)
    c.eval.assert_not_called()

def test_plan_tampering():
    c,q=setup();d=review_transitions(q,ROWS)["digest"]
    with pytest.raises(ValueError):apply_transitions(q,[T(A,"cancel",1),ROWS[1]],digest=d,confirmed=True)

def test_queue_binding():
    c,q=setup();d=review_transitions(q,ROWS)["digest"]
    with pytest.raises(ValueError):apply_transitions(RedisQueue(c,"other"),ROWS,digest=d,confirmed=True)

def test_duplicate_and_bounds():
    c,q=setup()
    for rows in ([],[ROWS[0]]*2,[T(A,"cancel",True)],[T(A,"cancel",0,1)],[T(B,"retry",0)]):
        with pytest.raises(ValueError):review_transitions(q,rows)
    c.eval.assert_not_called()

def test_invalid_response():
    c,q=setup();c.eval.return_value=True
    with pytest.raises(RuntimeError):review_transitions(q,ROWS)

def test_live_atomic_transitions():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis integration URL required")
    redis=pytest.importorskip("redis")
    c=redis.Redis.from_url(url)
    q=RedisQueue(c,namespace="test-"+uuid.uuid4().hex,max_attempts=1)
    q.register("mail",lambda *a:None)
    try:
        b=q.dispatch("mail");assert q.fail(q.claim())
        a=q.dispatch("mail",delay=60)
        rows=[T(a,"cancel",0),T(b,"retry",1)]
        d=review_transitions(q,rows)["digest"]
        assert q.retry(b,confirmed=True)
        assert not apply_transitions(q,rows,digest=d,confirmed=True)
        assert q.status(a)["state"]=="pending"
        assert q.fail(q.claim())
        d=review_transitions(q,rows)["digest"]
        assert apply_transitions(q,rows,digest=d,confirmed=True)
        assert q.status(a)["state"]=="cancelled"
        assert q.claim().id==b
    finally:c.delete(*q.keys);c.close()
