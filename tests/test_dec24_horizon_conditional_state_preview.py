import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.queue_supervision import Worker
from pyweb.horizon_controls import conditional_worker_router,set_paused

A,B="a"*32,"b"*32

@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"workers.db"))
    Worker.__table__.create(db.engine)
    now=int(time.time())
    with db.transaction() as s:
        s.add_all([Worker(id=A,state="idle",paused=False,started=now,seen=now,expires=now+600),
                   Worker(id=B,state="busy",paused=True,started=now,seen=now,expires=now+600)])
    yield db
    db.engine.dispose()

def test_snapshot_then_conditional_update(db):
    app=FastAPI()
    app.include_router(conditional_worker_router(db,lambda:1,lambda *a:True))
    with TestClient(app) as c:
        path="/horizon/workers/conditional-state"
        report=c.get(path,params=[("workers",A),("workers",B)])
        assert report.status_code==200
        assert report.headers["cache-control"]=="no-store"
        assert report.json()=={"workers":{A:False,B:True}}
        assert c.post(path,json={A:{"expected":False,"paused":True}}).status_code==200
        assert c.post(path,json={A:{"expected":False,"paused":True}}).status_code==409

def test_unknown_and_denied_indistinguishable(db):
    app=FastAPI()
    app.include_router(conditional_worker_router(db,lambda:1,lambda u,i,a:i!=B))
    with TestClient(app) as c:
        path="/horizon/workers/conditional-state"
        assert c.get(path,params={"workers":B}).status_code==403
        assert c.get(path,params={"workers":"c"*32}).status_code==403
        assert c.get(path,params=[("workers",A),("workers",A)]).status_code==422

def test_unauthenticated_and_denied_preflight():
    with pytest.raises(PermissionError):set_paused(None,None,[A],True,lambda *a:True)
    with pytest.raises(PermissionError):set_paused(None,1,[A,B],True,lambda u,i,a:i==A)
