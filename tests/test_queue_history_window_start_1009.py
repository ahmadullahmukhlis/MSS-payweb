from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,history

def test_window_does_not_include_negative_epoch_minutes(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:180)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    result=history(db,minutes=10,end_minute=2)
    assert result["minutes"]==3
    assert [p["minute"] for p in result["points"]]==[0,60,120]
    assert result["attempts"]==0
    db.engine.dispose()
