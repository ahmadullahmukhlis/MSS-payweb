import pytest
from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,runtime_distribution

def setup():
    db=Database("sqlite://")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([QueueAttempt(worker="a"*32,outcome="done",minute=100,runtime_ms=n) for n in (0,10,11,100,101)])
        s.add_all([QueueAttempt(worker="b"*32,outcome="failed",minute=100,runtime_ms=11),
                   QueueAttempt(worker="a"*32,outcome="retried",minute=99,runtime_ms=50),
                   QueueAttempt(worker="a"*32,outcome="done",minute=98,runtime_ms=0)])
    return db

def report(db,**options):
    return runtime_distribution(db,**{"actor":"admin","authorize":lambda *a:True,
        "minutes":2,"end_minute":100,"boundaries":[10,100],**options})

def test_inclusive_boundaries_and_window():
    data=report(setup())
    assert data["attempts"]==7
    assert data["outcomes"]=={"done":5,"failed":1,"retried":1}
    assert [r["attempts"] for r in data["buckets"]]==[2,4,1]
    assert data["buckets"][-1]["upper_inclusive_ms"] is None

def test_worker_outcome_filter_and_zero_fill():
    db=setup()
    data=report(db,worker="a"*32,outcomes=["failed","retried"])
    assert data["attempts"]==1 and data["outcomes"]=={"failed":0,"retried":1}
    assert [r["attempts"] for r in data["buckets"]]==[0,1,0]
    assert report(db,worker="c"*32)["attempts"]==0

def test_policy_and_validation():
    db=setup()
    with pytest.raises(PermissionError):report(db,authorize=lambda *a:False)
    for options in ({"boundaries":[100,10]},{"boundaries":[True]},{"outcomes":["done","done"]},{"minutes":0},{"worker":"bad"}):
        with pytest.raises(ValueError):report(db,**options,authorize=lambda *a:pytest.fail("policy called"))
