from datetime import datetime,timezone
from sqlalchemy import select,func
import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.notification_queue_adapter import NotificationJobs
from pyweb.notification_digest_queue import DigestQueue,DigestEvent
from pyweb.notification_durable_digest import DurableDigestQueue

def setup():
    db=Database("sqlite://")
    for model in (Job,InboxEvent):model.__table__.create(db.engine)
    queue=Queue(db)
    jobs=NotificationJobs(queue,{"mail":lambda *a:None})
    return db,queue,DigestQueue(jobs)

def event(identity,recipient="a",amount=1):
    return DigestEvent(identity,recipient,"mail","orders",
                       datetime(2026,1,1,tzinfo=timezone.utc),{"amount":amount})

def dispatch(service,events,**options):
    return service.dispatch("window",events,**{"actor":"operator","authorize":lambda *a:True,
        "consent":lambda *a:True,"render":lambda r,c,t,rows:{"rows":list(rows)},**options})

def counts(db):
    with db.transaction() as s:
        return tuple(s.scalar(select(func.count()).select_from(m)) for m in (Job,InboxEvent))

def test_replay_and_namespace_isolation():
    db,q,digests=setup()
    service=DurableDigestQueue(digests,namespace="app")
    first=dispatch(service,[event("x")])
    assert first[0].created and first[0].job_id>0
    duplicate=dispatch(service,[event("x")])
    assert not duplicate[0].created and duplicate[0].job_id is None
    assert duplicate[0].delivery_id==first[0].delivery_id
    assert counts(db)==(1,1)
    assert dispatch(DurableDigestQueue(digests,namespace="other"),[event("x")])[0].created
    assert counts(db)==(2,2)

def test_changed_payload_rejects_entire_batch():
    db,q,digests=setup()
    service=DurableDigestQueue(digests,namespace="app")
    dispatch(service,[event("x","z")])
    with pytest.raises(ValueError):
        dispatch(service,[event("new","a"),event("x","z",amount=2)])
    assert counts(db)==(1,1)

def test_enqueue_failure_rolls_back_receipts(monkeypatch):
    db,q,digests=setup()
    service=DurableDigestQueue(digests,namespace="app")
    original=q.dispatch
    def fail(name,payload,**options):
        if payload["recipient"]=="b":raise RuntimeError("failed")
        return original(name,payload,**options)
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):dispatch(service,[event("x"),event("y","b")])
    assert counts(db)==(0,0)
    monkeypatch.setattr(q,"dispatch",original)
    assert all(r.created for r in dispatch(service,[event("x"),event("y","b")]))

def test_replay_requires_current_authorization():
    db,q,digests=setup()
    service=DurableDigestQueue(digests,namespace="app")
    dispatch(service,[event("x")])
    with pytest.raises(PermissionError):dispatch(service,[event("x")],authorize=lambda *a:False)
    assert dispatch(service,[event("x")],consent=lambda *a:False)==()
    assert counts(db)==(1,1)
