import json
import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine,select,func
from sqlalchemy.orm import Session
from pyweb.queue import Queue,Job
from pyweb.mail_inbound_queue import InboundMailQueue,InboundMailRecord

RAW=b"From: sender@example.org\r\nTo: inbox@example.org\r\nSubject: Example\r\n\r\nPrivate body\r\n"


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
        InboundMailRecord.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s


def setup():
    db=DB()
    q=Queue(db)
    q.register("mail.inbound",lambda p:None)
    return db,q,InboundMailQueue(q,"mail.inbound")


def accept(service,raw=RAW,**options):
    return service.accept("provider","delivery-1",raw,**{"actor":"verified","authorize":lambda *a:True,**options})


def test_deduplication_and_private_job_payload():
    db,q,service=setup()
    first=accept(service)
    second=accept(InboundMailQueue(q,"mail.inbound"))
    assert first.created and not second.created and first.job_id==second.job_id
    with db.transaction() as s:
        row=s.get(Job,first.job_id)
        assert json.loads(row.payload)=={"inbound_mail_id":first.identity}
        assert s.scalar(select(func.count()).select_from(Job))==1
    assert service.read(first.identity,actor="worker",authorize=lambda *a:True)==RAW
    with pytest.raises(ValueError,match="conflict"):
        accept(service,RAW+b"changed")
    with pytest.raises(PermissionError):
        service.read(first.identity,actor=None,authorize=lambda *a:True)


def test_enqueue_failure_rolls_back(monkeypatch):
    db,q,service=setup()
    def fail(*a,**kw):
        raise RuntimeError("enqueue failed")
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):
        accept(service)
    with db.transaction() as s:
        assert s.scalar(select(func.count()).select_from(InboundMailRecord))==0


def test_admission():
    db,q,service=setup()
    with pytest.raises(PermissionError):
        accept(service,actor=None)
    with pytest.raises(ValueError):
        accept(InboundMailQueue(q,"mail.inbound",max_bytes=5))
    with db.transaction() as s:
        assert s.scalar(select(func.count()).select_from(Job))==0
