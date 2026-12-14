import time,json
from sqlalchemy import select
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_delivery import AlertState,publish
from pyweb.horizon_alerts import AlertPolicy
def test_alert_transition_and_recovery_only_once():
    db=Database("sqlite://")
    for model in (Job,QueueAttempt,AlertState):model.__table__.create(db.engine)
    q=Queue(db,history=True);q.register("alert",lambda payload:None)
    minute=int(time.time())//60
    try:
        with db.transaction() as s:s.add(QueueAttempt(worker="a"*32,outcome="failed",minute=minute,runtime_ms=1))
        policy=AlertPolicy(minimum_attempts=1)
        assert publish(q,"alert",policy=policy)[0]["active"] is True
        assert publish(q,"alert",policy=policy)==[]
        with db.transaction() as s:
            s.scalar(select(QueueAttempt)).outcome="done"
        assert publish(q,"alert",policy=policy)[0]["active"] is False
        assert publish(q,"alert",policy=policy)==[]
        with db.transaction() as s:assert len(list(s.scalars(select(Job))))==2
    finally:db.engine.dispose()
