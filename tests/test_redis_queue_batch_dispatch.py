from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_idempotent import dispatch_idempotent,SubmissionConflict
from pyweb.redis_queue_batch_dispatch import RedisSubmission as S,dispatch_batch,preview_submissions,submission_summary

def make():
    c=Mock()
    c.eval.return_value=[1,2]
    q=RedisQueue(c)
    q.register("mail",lambda *a:None)
    return c,q

def test_ordered_receipts():
    c,q=make()
    rows=dispatch_batch(q,[S("a","mail"),S("b","mail")])
    assert [r.created for r in rows]==[True,False]
    assert submission_summary(rows)=={"total":2,"created":1,"replayed":1}
    c.eval.assert_called_once()

def test_preview_mode():
    c,q=make()
    preview_submissions(q,[S("a","mail"),S("b","mail")])
    assert c.eval.call_args.args[4]=="preview"

def test_single_compatible():
    c,q=make();c.eval.return_value=1
    dispatch_idempotent(q,"mail",{"a":1},key="a",delay=10)
    args=c.eval.call_args.args[4:]
    c.eval.return_value=[1]
    dispatch_batch(q,[S("a","mail",{"a":1},10)])
    assert c.eval.call_args.args[5:]==args

def test_conflict():
    c,q=make();c.eval.return_value=[0]
    with pytest.raises(SubmissionConflict):dispatch_batch(q,[S("a","mail"),S("b","mail")])

def test_duplicate_preflight():
    c,q=make()
    with pytest.raises(ValueError):dispatch_batch(q,[S("a","mail"),S("a","mail")])
    c.eval.assert_not_called()

def test_aggregate_budget():
    c,q=make()
    with pytest.raises(ValueError):dispatch_batch(q,[S("a","mail","ab"),S("b","mail","ab")],total_bytes=7)
    c.eval.assert_not_called()

def test_invalid_second_row_preflight():
    c,q=make()
    with pytest.raises(ValueError):dispatch_batch(q,[S("a","mail"),S("b","unknown")])
    c.eval.assert_not_called()

def test_limits():
    c,q=make()
    for rows,opts in (([],{}),([S("a","mail")],{"maximum":True}),([S("a","mail"),S("b","mail")],{"maximum":1})):
        with pytest.raises(ValueError):dispatch_batch(q,rows,**opts)
    c.eval.assert_not_called()

def test_invalid_response():
    c,q=make();c.eval.return_value=[True,2]
    with pytest.raises(RuntimeError):dispatch_batch(q,[S("a","mail"),S("b","mail")])

def test_live_conflict_and_replay():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis integration URL required")
    redis=pytest.importorskip("redis")
    client=redis.Redis.from_url(url)
    q=RedisQueue(client,namespace="test-"+uuid.uuid4().hex)
    q.register("mail",lambda *a:None)
    try:
        first=dispatch_idempotent(q,"mail",1,key="a")
        with pytest.raises(SubmissionConflict):dispatch_batch(q,[S("b","mail",2),S("a","mail",3)])
        assert q.stats()["total"]==1
        preview=preview_submissions(q,[S("b","mail",2),S("a","mail",1)])
        assert q.stats()["total"]==1 and not preview[1].created
        rows=dispatch_batch(q,[S("b","mail",2),S("a","mail",1)])
        assert rows==preview and rows[1].id==first.id
        assert q.stats()["total"]==2
        assert not any(r.created for r in dispatch_batch(q,[S("b","mail",2),S("a","mail",1)]))
    finally:client.delete(*q.keys);client.close()
