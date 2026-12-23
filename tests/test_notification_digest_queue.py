from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import pytest
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from pyweb.queue import Queue, Job
from pyweb.notification_queue_adapter import NotificationJobs
from pyweb.notification_digest_queue import DigestQueue, DigestEvent


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s, s.begin():
            yield s


def setup(**options):
    db=DB()
    q=Queue(db)
    jobs=NotificationJobs(q,{"mail":lambda *a:None})
    return db,q,DigestQueue(jobs,**options)


def event(id, recipient="u", topic="orders", offset=0):
    return DigestEvent(id,recipient,"mail",topic,
                       datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(seconds=offset),{"id":id})


def render(recipient,channel,topic,records):
    return {"topic":topic,"ids":[r["event_id"] for r in records]}


def policies(**overrides):
    return {"actor":"admin","authorize":lambda *a:True,"consent":lambda *a:True,
            "render":render,**overrides}


def test_group_order_and_stable_identity():
    _,_,service=setup()
    events=[event("b",offset=2),event("a"),event("c",recipient="v")]
    first=service.prepare("window",events,**policies())
    assert len(first)==2
    assert first[0]["message"]["ids"]==["a","b"]
    assert first==service.prepare("window",list(reversed(events)),**policies())
    assert first[0]["delivery_id"]!=first[1]["delivery_id"]


def test_denial_and_consent():
    _,_,service=setup()
    with pytest.raises(PermissionError):
        service.prepare("window",[event("a"),event("b")],**policies(authorize=lambda a,e:e.event_id=="a"))
    assert service.prepare("window",[event("a")],**policies(consent=lambda *a:False))==()


def test_duplicate_and_budget():
    _,_,service=setup(max_events=1)
    with pytest.raises(ValueError):
        service.prepare("window",[event("a"),event("b")],**policies())
    _,_,service=setup()
    with pytest.raises(ValueError):
        service.prepare("window",[event("a"),event("a")],**policies())


def test_dispatch_rollback(monkeypatch):
    db,q,service=setup()
    original=q.dispatch
    def fail(name,payload,**kw):
        if payload["recipient"]=="v":
            raise RuntimeError("failed")
        return original(name,payload,**kw)
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):
        service.dispatch("window",[event("a"),event("b",recipient="v")],**policies())
    with db.transaction() as s:
        assert s.scalar(select(func.count()).select_from(Job))==0
    monkeypatch.setattr(q,"dispatch",original)
    assert len(service.dispatch("window",[event("a"),event("b",recipient="v")],**policies()))==2
