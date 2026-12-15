from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,history
import pytest

def test_worker_history_filter(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:6000)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([QueueAttempt(worker="a"*32,outcome="done",minute=100,runtime_ms=10),QueueAttempt(worker="b"*32,outcome="failed",minute=100,runtime_ms=20)])
    assert history(db,worker="a"*32)["attempts"]==1
    assert history(db,worker="a"*32)["average_runtime_ms"]==10
    assert history(db)["attempts"]==2
    with pytest.raises(ValueError):history(db,worker="bad")
    db.engine.dispose()
