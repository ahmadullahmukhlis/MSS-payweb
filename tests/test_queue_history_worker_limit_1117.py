from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,history
import pytest

def test_worker_limit_does_not_change_attempt_totals(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:600)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        for worker in ("a"*32,"b"*32,"c"*32):
            s.add(QueueAttempt(worker=worker,outcome="done",minute=10,runtime_ms=50))
    result=history(db,minutes=1,worker_limit=2)
    assert result["attempts"]==3
    assert [row["id"] for row in result["workers"]]==["a"*32,"b"*32]
    with pytest.raises(ValueError):history(db,worker_limit=True)
    db.engine.dispose()
