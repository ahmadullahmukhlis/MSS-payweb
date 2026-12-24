from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_alerts import AlertPolicy
from pyweb.horizon_worker_history import worker_history,history_batch,history_fleet_alerts

A,B,C="a"*32,"b"*32,"c"*32

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        QueueAttempt.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():
            yield s

def database():
    db=DB()
    with db.transaction() as s:
        for worker,outcome,minute,ms in [(A,"done",10,10),(A,"failed",9,30),(B,"retried",10,5),(A,"done",8,100),(A,"done",11,100),(C,"done",10,100)]:
            s.add(QueueAttempt(worker=worker,outcome=outcome,minute=minute,runtime_ms=ms))
    return db

def test_single_query_and_equivalence():
    db=database()
    before=db.calls
    authorized=[]
    rows=history_batch(db,"u",[B,A],lambda u,w:authorized.append(w) or True,minutes=2,now=600)
    assert db.calls==before+1
    assert authorized==[B,A]
    assert rows==tuple(worker_history(db,"u",w,lambda *a:True,minutes=2,now=600) for w in (B,A))
    assert rows[1]["average_runtime_ms"]==20

def test_empty_worker_and_alert_policies():
    db=database()
    empty="d"*32
    report=history_fleet_alerts(db,"u",[A,B,empty],lambda *a:True,minutes=2,now=600,
       policies={A:AlertPolicy(minimum_attempts=2,failure_percent=50),B:AlertPolicy(minimum_attempts=2),empty:AlertPolicy()})
    assert report["unhealthy"]==(A,)
    assert report["insufficient_samples"]==(B,empty)
    assert report["workers"][empty]["attempts"]==0

def test_preflight_denial_and_invalid_policy():
    with pytest.raises(PermissionError):
        history_batch(None,"u",[A,B],lambda u,w:w==A,now=600)
    with pytest.raises(ValueError):
        history_fleet_alerts(None,"u",[A,B],lambda *a:True,policies={A:AlertPolicy()})
    with pytest.raises(ValueError):
        history_batch(None,"u",[A],lambda *a:True,minutes=True)
