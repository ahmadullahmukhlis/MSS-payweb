from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from pyweb.queue import Queue, Job
from pyweb.scheduler_durable_queue_dispatch import DurableScheduleQueue, ScheduledDispatch, ScheduleConflict


class DB:
    def __init__(self):
        self.engine = create_engine("sqlite://")
        Job.__table__.create(self.engine)
        ScheduledDispatch.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s, s.begin():
            yield s


def setup():
    db=DB()
    queue=Queue(db)
    queue.register("report", lambda p:None)
    return db,queue,DurableScheduleQueue(queue)


def count(db):
    with db.transaction() as s:
        return s.scalar(select(func.count()).select_from(Job))


def test_same_slot_deduplicates_across_instances():
    db,q,service=setup()
    instant=datetime.now(timezone.utc)
    first=service.dispatch("daily",instant,"report",{"x":1,"y":2})
    second=DurableScheduleQueue(q).dispatch("daily",instant.astimezone(timezone(timedelta(hours=3))),
                                            "report",{"y":2,"x":1})
    assert first.created and not second.created
    assert first.job_id==second.job_id and count(db)==1
    assert service.receipt("daily",instant)==second
    assert service.receipt("missing",instant) is None


def test_distinct_namespace_and_time():
    db,q,service=setup()
    instant=datetime.now(timezone.utc)
    service.dispatch("daily",instant,"report")
    service.dispatch("daily",instant+timedelta(seconds=1),"report")
    DurableScheduleQueue(q,namespace="other").dispatch("daily",instant,"report")
    assert count(db)==3


def test_conflict_and_rollback():
    db,q,service=setup()
    instant=datetime.now(timezone.utc)
    service.dispatch("daily",instant,"report",1)
    with pytest.raises(ScheduleConflict):
        service.dispatch("daily",instant,"report",2)
    assert count(db)==1


def test_failed_enqueue_does_not_leave_receipt(monkeypatch):
    db,q,service=setup()
    instant=datetime.now(timezone.utc)
    def fail(*args,**kwargs):
        raise RuntimeError("queue unavailable")
    monkeypatch.setattr(q,"dispatch_at",fail)
    with pytest.raises(RuntimeError):
        service.dispatch("daily",instant,"report")
    assert service.receipt("daily",instant) is None
    assert count(db)==0


def test_validation():
    db,q,service=setup()
    with pytest.raises(ValueError):
        service.dispatch("daily",datetime.now(),"report")
    with pytest.raises(ValueError):
        service.dispatch("daily",datetime.now(timezone.utc),"unknown")
    with pytest.raises(ValueError):
        DurableScheduleQueue(q,max_payload_bytes=10).dispatch(
            "daily",datetime.now(timezone.utc),"report","too large")
    assert count(db)==0
