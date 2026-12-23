import pytest
from pyweb.database import Database
from pyweb.queue_supervision import Worker,WorkerRegistry
A="a"*32
B="b"*32
@pytest.fixture
def w():
    db=Database("sqlite://")
    Worker.__table__.create(db.engine)
    registry=WorkerRegistry(db)
    registry.start(A); registry.start(B)
    try: yield registry
    finally: db.dispose()

def test_status_many(w):
    assert w.status_many([A,'c'*32])[A]['state']=='idle'

def test_missing_workers(w):
    assert w.missing_workers([A,'c'*32])==('c'*32,)

def test_require_workers(w):
    assert w.require_workers([A])[A]['id']==A

def test_active_ids(w):
    assert w.active_ids()==(A,B)

def test_paused_ids(w):
    w.pause(A)
    assert w.paused_ids()==(A,)

def test_resume_many(w):
    w.pause_many([A,B])
    assert w.resume_many([A,B])==2

def test_stop_many(w):
    assert w.stop_many([A,B])==2

def test_heartbeat_age(w):
    assert w.heartbeat_age(A)>=0

def test_expires_in(w):
    assert w.expires_in(A)>0

def test_capacity_report(w):
    assert w.capacity_report()['available']==2
