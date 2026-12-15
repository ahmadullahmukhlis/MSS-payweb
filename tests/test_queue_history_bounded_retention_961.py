from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,prune_batch

def test_retention_batch(monkeypatch):
    monkeypatch.setattr("pyweb.queue_history.time.time",lambda:10000*60)
    db=Database("sqlite:///:memory:")
    QueueAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        for minute in (1,2,9999):
            s.add(QueueAttempt(worker="a",outcome="done",minute=minute,runtime_ms=1))
    assert prune_batch(db,days=1,limit=1)=={"removed":1,"more":True}
    assert prune_batch(db,days=1)=={"removed":1,"more":False}
    assert prune_batch(db,days=1)=={"removed":0,"more":False}
    db.engine.dispose()
