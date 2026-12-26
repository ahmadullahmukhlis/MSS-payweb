from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.redis_job_queue import RedisQueue
from pyweb.horizon_redis_review import redis_review_router

A="a"*32
B="b"*32
ROOT="/horizon/redis/mail"
SCHEDULE={"changes":[{"id":A,"expected_ms":100,"available_ms":200}]}
TRANSITION={"changes":[{"id":A,"action":"cancel","expected_attempt":0}]}

def setup(policy=lambda *a:True):
    backend=Mock()
    q=RedisQueue(backend,"mail")
    app=FastAPI()
    app.include_router(redis_review_router({"mail":q},lambda:1,policy))
    return TestClient(app),backend

def test_inventory():
    c,b=setup();b.eval.return_value=[1000,1,[A,"mail","pending",0,3,200]]
    r=c.get(ROOT+"/inventory")
    assert r.status_code==200 and r.json()["items"][0]["due"]
    assert r.headers["Cache-Control"]=="private, no-store"
    assert "payload" not in r.json()["items"][0]

def test_inventory_policy():
    p=Mock(return_value=False);c,b=setup(p)
    assert c.get(ROOT+"/inventory?state=terminal").status_code==403
    p.assert_called_once_with(1,"inventory:terminal","mail",None)
    b.eval.assert_not_called()

def test_schedule_status():
    c,b=setup();b.eval.return_value=[100,-1]
    assert c.post(ROOT+"/schedule/status",json={"identities":[A,B]}).json()=={"items":{A:100,B:None}}

def test_review_and_apply_schedule():
    c,b=setup();b.eval.return_value=1
    review=c.post(ROOT+"/schedule/review",json=SCHEDULE).json()
    assert review["ready"]
    r=c.post(ROOT+"/schedule/apply",json={**SCHEDULE,"digest":review["digest"],"confirmed":True})
    assert r.status_code==200 and r.json()=={"changed":True}

def test_schedule_stale():
    c,b=setup();b.eval.return_value=1
    d=c.post(ROOT+"/schedule/review",json=SCHEDULE).json()["digest"]
    b.eval.return_value=0
    assert c.post(ROOT+"/schedule/apply",json={**SCHEDULE,"digest":d,"confirmed":True}).status_code==409

def test_transition_review_and_apply():
    c,b=setup();b.eval.return_value=1
    d=c.post(ROOT+"/transitions/review",json=TRANSITION).json()["digest"]
    assert c.post(ROOT+"/transitions/apply",json={**TRANSITION,"digest":d,"confirmed":True}).status_code==200

def test_all_policies_before_backend():
    c,b=setup(lambda user,action,name,identity:identity!=B)
    changes=TRANSITION["changes"]+[{"id":B,"action":"retry","expected_attempt":1}]
    assert c.post(ROOT+"/transitions/review",json={"changes":changes}).status_code==403
    b.eval.assert_not_called()

def test_confirmation_and_digest():
    c,b=setup();b.eval.return_value=1
    d=c.post(ROOT+"/transitions/review",json=TRANSITION).json()["digest"]
    b.reset_mock()
    assert c.post(ROOT+"/transitions/apply",json={**TRANSITION,"digest":d,"confirmed":False}).status_code==403
    assert c.post(ROOT+"/transitions/apply",json={**TRANSITION,"digest":"0"*64,"confirmed":True}).status_code==422
    b.eval.assert_not_called()

def test_strict_input():
    c,b=setup()
    assert c.post(ROOT+"/schedule/review",json={"changes":[{"id":A,"expected_ms":True,"available_ms":200}]}).status_code==422
    assert c.get(ROOT+"/inventory?limit=101").status_code==422
    b.eval.assert_not_called()

def test_private_backend_failure():
    c,b=setup();b.eval.side_effect=RuntimeError("secret redis detail")
    r=c.get(ROOT+"/inventory")
    assert r.status_code==503 and "secret redis detail" not in r.text
