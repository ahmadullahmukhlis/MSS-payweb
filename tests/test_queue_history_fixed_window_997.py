import pytest
from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,history

def test_fixed_history_window(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:6000)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        for minute in (97,98,99,100):
            s.add(QueueAttempt(worker="a"*32,outcome="done",minute=minute,runtime_ms=10))
    result=history(db,minutes=2,end_minute=98)
    assert result["attempts"]==2
    assert [p["minute"] for p in result["points"]]==[97*60,98*60]
    with pytest.raises(ValueError):history(db,end_minute=101)
    with pytest.raises(ValueError):history(db,end_minute=True)
    db.engine.dispose()
