import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_reviewed_retries import ReviewedRetries,RetryConflict

P={"actor":"admin","authorize":lambda *a:True}
@pytest.fixture
def setup():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    q=Queue(db);q.register("mail",lambda p:None)
    with db.transaction() as s:
        for i in range(2):s.add(Job(name="mail",payload='{"private":"secret"}',state="failed",attempts=3,available=0,error="private error"))
    r=ReviewedRetries(q,b"k"*32,namespace="app",scope=lambda a:a,clock=lambda:100)
    try:yield db,r
    finally:db.engine.dispose()

def states(db):
    with db.transaction() as s:return tuple(s.scalars(select(Job.state).order_by(Job.id)))

def test_review_private(setup):
    db,r=setup;row=r.review([1,2],**P)
    assert row["ready"] and len(row["items"])==2
    assert "secret" not in str(row) and "private error" not in str(row)
    assert states(db)==("failed","failed")

def test_atomic_execution(setup):
    db,r=setup;token=r.review([2,1],delay=10,**P)["token"]
    assert r.execute(token,confirmed=True,**P)=={"retried":(2,1),"count":2,"available":110}
    assert states(db)==("pending","pending")
    with db.transaction() as s:
        assert all(j.attempts==0 and j.error is None and j.available==110 for j in s.scalars(select(Job)))

def test_replay_conflict(setup):
    db,r=setup;token=r.review([1,2],**P)["token"];r.execute(token,confirmed=True,**P)
    with pytest.raises(RetryConflict):r.execute(token,confirmed=True,**P)

def test_changed_payload(setup):
    db,r=setup;token=r.review([1,2],**P)["token"]
    with db.transaction() as s:s.get(Job,2).payload="null"
    with pytest.raises(RetryConflict):r.execute(token,confirmed=True,**P)
    assert states(db)==("failed","failed")

def test_policy_recheck(setup):
    db,r=setup;token=r.review([1,2],**P)["token"]
    with pytest.raises(PermissionError):r.execute(token,confirmed=True,actor="admin",authorize=lambda a,j:j.id==1)
    assert states(db)==("failed","failed")

def test_scope_binding(setup):
    db,r=setup;token=r.review([1],**P)["token"]
    with pytest.raises(PermissionError):r.execute(token,confirmed=True,actor="other",authorize=lambda *a:True)

def test_confirmation(setup):
    db,r=setup;token=r.review([1],**P)["token"]
    with pytest.raises(PermissionError):r.execute(token,**P)

def test_group_ineligible(setup):
    db,r=setup
    with db.transaction() as s:s.get(Job,2).group_id="group"
    row=r.review([1,2],**P)
    assert not row["ready"] and row["token"] is None

def test_tamper(setup):
    db,r=setup;token=r.review([1],**P)["token"]
    with pytest.raises(ValueError):r.execute(token[:-1]+("1" if token[-1]=="0" else "0"),confirmed=True,**P)

def test_missing_handler(setup):
    db,r=setup;token=r.review([1],**P)["token"];r.queue.unregister("mail")
    with pytest.raises(RetryConflict):r.execute(token,confirmed=True,**P)
