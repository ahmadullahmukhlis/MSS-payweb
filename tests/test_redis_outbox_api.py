from unittest.mock import Mock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_outbox import RedisOutbox,RedisOutboxEntry
from pyweb.redis_outbox_api import outbox_router

ROOT="/horizon/outbox/mail"

@pytest.fixture
def setup():
    db=Database("sqlite://")
    RedisOutboxEntry.__table__.create(db.engine)
    backend=Mock();backend.eval.return_value=1
    q=RedisQueue(backend);q.register("mail",lambda *a:None)
    o=RedisOutbox(db,q)
    with db.transaction() as s:i=o.enqueue(s,"mail",{"private":1})
    denied=set()
    app=FastAPI();app.include_router(outbox_router({"mail":o},lambda:1,
        lambda u,n,a,i:(a,i) not in denied))
    with TestClient(app) as c:yield c,backend,i,denied
    db.engine.dispose()

def test_counts(setup):
    c,b,i,_=setup
    r=c.get(ROOT+"/counts")
    assert r.json()=={"pending":1,"delivered":0,"total":1}
    assert r.headers["Cache-Control"]=="private, no-store"

def test_inventory_projection(setup):
    c,b,i,_=setup
    assert set(c.get(ROOT+"/inventory").json()["items"][0])=={"id","name","delivered","job_id"}

def test_status(setup):
    c,b,i,_=setup
    assert c.get(ROOT+"/entries/"+i).json()["id"]==i
    assert c.get(ROOT+"/entries/"+"0"*32).status_code==404

def test_drain(setup):
    c,b,i,_=setup
    r=c.post(ROOT+"/drain",json={"confirmed":True})
    assert r.status_code==200 and r.json()["delivered"]==1
    assert c.get(ROOT+"/counts").json()["pending"]==0

def test_drain_confirmation(setup):
    c,b,i,_=setup
    assert c.post(ROOT+"/drain",json={"confirmed":False}).status_code==403
    assert c.post(ROOT+"/drain",json={"confirmed":1}).status_code==422
    b.eval.assert_not_called()

def test_row_authorization(setup):
    c,b,i,d=setup;d.add(("dispatch",i))
    assert c.post(ROOT+"/drain",json={"confirmed":True}).status_code==403
    b.eval.assert_not_called()

def test_cleanup(setup):
    c,b,i,_=setup
    receipt=c.post(ROOT+"/drain",json={"confirmed":True}).json()["items"][0]
    rows=[{"id":i,"job_id":receipt["job_id"]}]
    review=c.post(ROOT+"/cleanup/review",json={"entries":rows}).json()
    result=c.post(ROOT+"/cleanup/apply",json={"entries":rows,"digest":review["digest"],"confirmed":True})
    assert result.status_code==200 and result.json()["deleted"]==1
    b.eval.assert_called_once()

def test_pending_cleanup_conflict(setup):
    c,b,i,_=setup
    rows=[{"id":i,"job_id":"0"*32}]
    review=c.post(ROOT+"/cleanup/review",json={"entries":rows}).json()
    assert not review["ready"]
    assert c.post(ROOT+"/cleanup/apply",json={"entries":rows,"digest":review["digest"],"confirmed":True}).status_code==409
    b.eval.assert_not_called()

def test_private_backend_error(setup):
    c,b,i,_=setup;b.eval.side_effect=RuntimeError("secret")
    r=c.post(ROOT+"/drain",json={"confirmed":True})
    assert r.status_code==503 and "secret" not in r.text

def test_unknown_queue_and_bounds(setup):
    c,b,i,_=setup
    assert c.get("/horizon/outbox/unknown/counts").status_code==403
    assert c.post(ROOT+"/drain",json={"confirmed":True,"limit":101}).status_code==422
