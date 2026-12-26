from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.redis_job_queue import RedisQueue
from pyweb.horizon_redis_controls import redis_controls_router

ID="a"*32
ROOT="/horizon/redis/a"

def setup(policy=lambda *a:True,user=1):
    q=RedisQueue(Mock(),"a")
    q.cancel=Mock(return_value=True)
    q.retry=Mock(return_value=True)
    q.recover=Mock(return_value=2)
    q.purge=Mock(return_value=1)
    app=FastAPI()
    app.include_router(redis_controls_router({"a":q},lambda:user,policy))
    return TestClient(app),q

def test_cancel():
    c,q=setup()
    r=c.post(ROOT+"/jobs/"+ID+"/cancel",json={"confirmed":True})
    assert r.status_code==200 and r.json()=={"id":ID,"changed":True}
    assert r.headers["Cache-Control"]=="private, no-store"
    q.cancel.assert_called_once_with(ID)

def test_retry_delay():
    c,q=setup()
    assert c.post(ROOT+"/jobs/"+ID+"/retry",json={"confirmed":True,"delay":5}).status_code==200
    q.retry.assert_called_once_with(ID,confirmed=True,delay=5)

def test_recovery():
    c,q=setup()
    assert c.post(ROOT+"/recover",json={"confirmed":True,"limit":3}).json()=={"recovered":2}
    q.recover.assert_called_once_with(limit=3)

def test_purge():
    c,q=setup()
    assert c.post(ROOT+"/purge",json={"confirmed":True,"older_than":60,"limit":3}).json()=={"purged":1}
    q.purge.assert_called_once_with(older_than=60,limit=3,confirmed=True)

def test_confirmation():
    c,q=setup()
    assert c.post(ROOT+"/recover",json={"confirmed":False}).status_code==403
    assert c.post(ROOT+"/recover",json={"confirmed":1}).status_code==422
    q.recover.assert_not_called()

def test_action_policy():
    policy=Mock(return_value=False);c,q=setup(policy)
    assert c.post(ROOT+"/jobs/"+ID+"/cancel",json={"confirmed":True}).status_code==403
    policy.assert_called_once_with(1,"cancel","a",ID)
    q.cancel.assert_not_called()

def test_unavailable_queue_and_actor():
    c,q=setup(user=None)
    assert c.post(ROOT+"/recover",json={"confirmed":True}).status_code==403
    assert c.post("/horizon/redis/unknown/recover",json={"confirmed":True}).status_code==403
    q.recover.assert_not_called()

def test_invalid_bounds():
    c,q=setup()
    assert c.post(ROOT+"/purge",json={"confirmed":True,"limit":1001}).status_code==422
    assert c.post(ROOT+"/purge",json={"confirmed":True,"unknown":True}).status_code==422
    q.purge.assert_not_called()

def test_conflict_private():
    c,q=setup();q.cancel.return_value=False
    r=c.post(ROOT+"/jobs/"+ID+"/cancel",json={"confirmed":True})
    assert r.status_code==409 and r.headers["Cache-Control"]=="private, no-store"

def test_ambiguous_backend_outcome():
    c,q=setup();q.recover.side_effect=RuntimeError("redis secret")
    r=c.post(ROOT+"/recover",json={"confirmed":True})
    assert r.status_code==503 and "redis secret" not in r.text
