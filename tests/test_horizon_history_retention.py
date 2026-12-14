import pytest
from sqlalchemy import select,func
from pyweb import Database
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_history_retention import prune_attempts

def test_bounded_cleanup_retains_cutoff_and_recent_rows():
    db=Database("sqlite://");QueueAttempt.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for minute in (1,2,3,1440,1500):s.add(QueueAttempt(worker="a"*32,outcome="done",minute=minute,runtime_ms=5))
        assert prune_attempts(db,days=1,limit=2,now=2880*60)=={"removed":2,"more":True}
        assert prune_attempts(db,days=1,limit=2,now=2880*60)=={"removed":1,"more":False}
        with db.transaction() as s:assert list(s.scalars(select(QueueAttempt.minute).order_by(QueueAttempt.minute)))==[1440,1500]
        with pytest.raises(ValueError):prune_attempts(db,limit=0)
    finally:db.engine.dispose()
