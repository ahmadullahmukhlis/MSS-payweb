import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job

def test_reschedule_pending_only(monkeypatch):
    db=Database("sqlite:///:memory:")
    Job.__table__.create(db.engine)
    q=Queue(db);q.register("work",lambda payload:None)
    monkeypatch.setattr("pyweb.queue.time.time",lambda:100)
    identity=q.dispatch("work")
    assert q.reschedule(identity,30)
    with db.transaction() as s:
        assert s.get(Job,identity).available==130
    assert q.cancel(identity)
    assert not q.reschedule(identity,20)
    with pytest.raises(ValueError):q.reschedule(identity,True)
    db.engine.dispose()
