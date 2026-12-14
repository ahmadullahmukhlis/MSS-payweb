import pytest
from pyweb import Database
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_worker_history import worker_history

def test_worker_isolation_and_window():
    db=Database("sqlite://")
    QueueAttempt.__table__.create(db.engine)
    worker="a"*32
    try:
        with db.transaction() as s:
            for w,outcome,minute,ms in [(worker,"done",10,40),(worker,"failed",9,60),(worker,"done",8,1000),("b"*32,"done",10,1000)]:
                s.add(QueueAttempt(worker=w,outcome=outcome,minute=minute,runtime_ms=ms))
        r=worker_history(db,1,worker,lambda *a:True,minutes=2,now=600)
        assert r["counts"]=={"done":1,"failed":1,"retried":0}
        assert r["average_runtime_ms"]==50
        with pytest.raises(PermissionError):worker_history(db,1,worker,lambda *a:False)
        assert worker_history(db,1,"c"*32,lambda *a:True,now=600)["average_runtime_ms"] is None
    finally:db.engine.dispose()
