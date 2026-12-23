import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.horizon_controls import *
A="a"*32
B="b"*32
def allow(*args): return True

@pytest.fixture
def db():
    from sqlalchemy.pool import StaticPool
    engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
    Worker.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin(): yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([Worker(id=A,state="idle",paused=False,started=1,seen=1,expires=100),Worker(id=B,state="idle",paused=True,started=1,seen=1,expires=100)])
    yield db
    engine.dispose()

def test_selection():
    assert worker_selection([B,A])==(A,B)
    with pytest.raises(ValueError): worker_selection([A,A])

def test_plan():
    assert worker_transition_plan({A:(False,True)})==((A,False,True),)

def test_authorize():
    with pytest.raises(PermissionError): worker_authorized_plan("u",{A:(False,True)},lambda *a:False)

def test_atomic_conflict(db):
    assert not compare_worker_states(db,"u",{A:(False,True),B:(False,True)},allow,now=5)
    assert worker_state_snapshot(db,"u",[A,B],allow,now=5)=={A:False,B:True}

def test_require(db):
    with pytest.raises(WorkerStateConflict): require_worker_states(db,"u",{A:(True,False)},allow,now=5)

def test_pause(db):
    assert pause_running_workers(db,"u",[A],allow,now=5)

def test_resume(db):
    assert resume_paused_workers(db,"u",[B],allow,now=5)

def test_summary():
    assert worker_transition_summary({A:(False,True),B:(True,False)})=={"workers":2,"pause":1,"resume":1,"unchanged":0}

def test_snapshot_expired(db):
    with pytest.raises(LookupError): worker_state_snapshot(db,"u",[A],allow,now=100)

def test_router(db):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI()
    app.include_router(conditional_worker_router(db,lambda:"u",allow))
    assert TestClient(app).post("/horizon/workers/conditional-state",json={A:{"expected":False,"paused":True}}).status_code==409
