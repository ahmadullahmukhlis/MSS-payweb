from pyweb.database import Database
from pyweb.queue import Queue,Job
import pytest

def test_ready_count_excludes_delayed_and_cancelled(monkeypatch):
    monkeypatch.setattr("pyweb.queue.time.time",lambda:100)
    db=Database("sqlite:///:memory:")
    Job.__table__.create(db.engine)
    q=Queue(db)
    assert q.ready_count()==0
    q.register("work",lambda p:None)
    q.register("other",lambda p:None)
    q.dispatch("work")
    q.dispatch("work",delay=30)
    q.cancel(q.dispatch("work"))
    q.dispatch("other")
    assert q.ready_count()==2
    assert q.ready_count(name="work")==1
    with pytest.raises(ValueError):q.ready_count(name="unknown")
    db.engine.dispose()
