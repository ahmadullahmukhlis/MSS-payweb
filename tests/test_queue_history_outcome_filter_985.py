from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,history
import pytest

def test_outcome_filter(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:6000)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([QueueAttempt(worker="a"*32,outcome="done",minute=100,runtime_ms=10),QueueAttempt(worker="a"*32,outcome="failed",minute=100,runtime_ms=50)])
    summary=history(db,outcome="failed")
    assert summary["attempts"]==1
    assert summary["average_runtime_ms"]==50
    assert summary["points"][-1]["done"]==0
    assert summary["workers"][0]["attempts"]==1
    with pytest.raises(ValueError):history(db,outcome="running")
    db.engine.dispose()
