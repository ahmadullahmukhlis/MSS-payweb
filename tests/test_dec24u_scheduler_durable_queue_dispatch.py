from datetime import datetime,timezone,timedelta
from sqlalchemy import select,func
import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.scheduler_durable_queue_dispatch import DurableScheduleQueue,ScheduledDispatch,ScheduleConflict

def setup():
    db=Database("sqlite://")
    for m in (Job,ScheduledDispatch):m.__table__.create(db.engine)
    q=Queue(db);q.register("report",lambda p:None)
    return db,q,DurableScheduleQueue(q)

def counts(db):
    with db.transaction() as s:
        return tuple(s.scalar(select(func.count()).select_from(m)) for m in (Job,ScheduledDispatch))

def dispatch(service,entries,**options):
    return service.dispatch_many(entries,**{"actor":"operator","authorize":lambda *a:True,**options})

def test_replay_and_original_order():
    db,q,s=setup();now=datetime.now(timezone.utc)
    rows=[("b",now,"report",{"n":2}),("a",now,"report",{"n":1})]
    first=dispatch(s,rows)
    assert all(r.created for r in first)
    assert [r.run_key for r in first]==[s._key(row[0],now) for row in rows]
    replay=dispatch(s,rows)
    assert [r.job_id for r in replay]==[r.job_id for r in first]
    assert not any(r.created for r in replay)
    assert counts(db)==(2,2)

def test_conflicting_replay_rolls_back_new_occurrences():
    db,q,s=setup();now=datetime.now(timezone.utc)
    s.dispatch("existing",now,"report",1)
    with pytest.raises(ScheduleConflict):
        dispatch(s,[("new",now,"report",3),("existing",now,"report",2)])
    assert counts(db)==(1,1)

def test_full_preflight_and_policy_copy():
    db,q,s=setup();now=datetime.now(timezone.utc)
    payload={"items":[1]}
    rows=[("a",now,"report",payload)]
    def permit(actor,namespace,name,instant,handler,value):
        value["items"][0]=99
        return True
    dispatch(s,rows,authorize=permit)
    assert not s.dispatch("a",now,"report",payload).created
    for bad in (rows+rows, [("b",now,"report",{1:"lossy"})]):
        with pytest.raises(ValueError):dispatch(s,bad,authorize=lambda *a:pytest.fail("policy called"))
    with pytest.raises(PermissionError):dispatch(s,[("b",now,"report",{})],authorize=lambda *a:False)
    with pytest.raises(ValueError):dispatch(s,rows,max_total_bytes=1)
    assert counts(db)==(1,1)

def test_queue_failure_rolls_back(monkeypatch):
    db,q,s=setup();now=datetime.now(timezone.utc)
    original=q.dispatch_at
    def fail(handler,instant,payload,**options):
        if payload==2:raise RuntimeError("failed")
        return original(handler,instant,payload,**options)
    monkeypatch.setattr(q,"dispatch_at",fail)
    with pytest.raises(RuntimeError):dispatch(s,[("a",now,"report",1),("b",now,"report",2)])
    assert counts(db)==(0,0)
