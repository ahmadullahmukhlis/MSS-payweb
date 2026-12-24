from fastapi import FastAPI,HTTPException,Header
from fastapi.testclient import TestClient
import pytest
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_reports_api import reports_router

A,B="a"*32,"b"*32

@pytest.fixture
def queue():
    db=Database("sqlite://")
    for model in (Job,QueueAttempt):model.__table__.create(db.engine)
    q=Queue(db)
    q.register("a",lambda p:p)
    q.register("b",lambda p:p)
    yield q
    db.engine.dispose()

def client(q,authorize):
    app=FastAPI()
    def current(x_user:int=Header(0)):
        if not x_user:raise HTTPException(401)
        return x_user
    app.include_router(reports_router(q,current,authorize))
    return TestClient(app)

def test_fleet_route_and_no_store(queue):
    seen=[]
    with client(queue,lambda u,a,k:seen.append((u,a,k)) or True) as c:
        response=c.get("/horizon/reports/fleet/history",params=[("workers",B),("workers",A)],headers={"X-User":"1"})
        assert response.status_code==200
        assert response.headers["cache-control"]=="private, no-store"
        data=response.json()
        assert [r["worker"] for r in data["workers"]]==[B,A]
        assert data["summary"]["attempts"]==0
        assert seen==[(1,"worker_history",B),(1,"worker_history",A)]

def test_admission_and_existing_policy_names(queue):
    with client(queue,lambda u,a,k:a=="backlog" and k=="a") as c:
        headers={"X-User":"1"}
        assert c.get("/horizon/reports/admission",params={"names":"a"},headers=headers).json()["totals"]["due"]==0
        assert c.get("/horizon/reports/admission",params=[("names","a"),("names","b")],headers=headers).status_code==403

def test_denial_and_validation(queue):
    with client(queue,lambda u,a,k:k==A) as c:
        h={"X-User":"1"}
        assert c.get("/horizon/reports/fleet/history",params=[("workers",A),("workers",B)],headers=h).status_code==403
        assert c.get("/horizon/reports/fleet/history",params=[("workers",A),("workers",A)],headers=h).status_code==422
        assert c.get("/horizon/reports/fleet/history",params={"workers":A}).status_code==401
