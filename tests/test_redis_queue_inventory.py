from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_inventory import queue_inventory,authorized_inventory
A="a"*32;B="b"*32
def setup():
    c=Mock();q=RedisQueue(c)
    c.eval.return_value=[1000,2,[A,"mail","pending",0,3,500],[B,"mail","pending",0,3,2000]]
    return c,q

def test_pending_private():
    c,q=setup();page=queue_inventory(q)
    assert page["items"][0]["due"] and not page["items"][1]["due"]
    assert set(page["items"][0])=={"id","name","state","attempts","maximum","available_ms","due"}

def test_next_offset():
    c,q=setup();page=queue_inventory(q,limit=1)
    assert len(page["items"])==1 and page["next_offset"]==1

def test_running():
    c,q=setup();c.eval.return_value=[1000,1,[A,"mail","running",1,3,999]]
    assert queue_inventory(q,state="running")["items"][0]["expired"]

def test_terminal():
    c,q=setup();c.eval.return_value=[1000,1,[A,"mail","failed",3,3,999]]
    assert queue_inventory(q,state="terminal")["items"][0]["finished_ms"]==999

def test_empty_offset():
    c,q=setup();c.eval.return_value=[1000,2]
    assert queue_inventory(q,offset=2)["items"]==[]

def test_admission():
    c,q=setup()
    for options in ({"state":"unknown"},{"offset":True},{"limit":101}):
        with pytest.raises(ValueError):queue_inventory(q,**options)
    c.eval.assert_not_called()

def test_wrong_state():
    c,q=setup();c.eval.return_value=[1000,1,[A,"mail","failed",1,3,0]]
    with pytest.raises(RuntimeError):queue_inventory(q)

def test_duplicate_and_order():
    c,q=setup()
    c.eval.return_value=[1000,2,[A,"mail","pending",0,3,500],[A,"mail","pending",0,3,600]]
    with pytest.raises(RuntimeError):queue_inventory(q)
    c.eval.return_value=[1000,2,[B,"mail","pending",0,3,500],[A,"mail","pending",0,3,500]]
    with pytest.raises(RuntimeError):queue_inventory(q)

def test_authorize_before_backend():
    c,q=setup()
    with pytest.raises(PermissionError):authorized_inventory(q,1,lambda *a:False)
    c.eval.assert_not_called()
    assert authorized_inventory(q,1,lambda *a:True)["total"]==2

def test_live_inventory():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis required")
    redis=pytest.importorskip("redis");client=redis.Redis.from_url(url)
    q=RedisQueue(client,namespace="test-"+uuid.uuid4().hex);q.register("mail",lambda *a:None)
    try:
        a=q.dispatch("mail");b=q.dispatch("mail",delay=30)
        assert {r["id"] for r in queue_inventory(q)["items"]}=={a,b}
        job=q.claim()
        assert queue_inventory(q,state="running")["items"][0]["id"]==job.id
        q.acknowledge(job)
        assert queue_inventory(q,state="terminal")["items"][0]["state"]=="completed"
    finally:client.delete(*q.keys);client.close()
