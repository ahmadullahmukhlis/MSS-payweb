import pytest
from pyweb import mail_transactional_queue as m
from types import SimpleNamespace
class Queue:
    def register(self,n,c):self.callback=c
    def dispatch(self,n,p,**kw):return p
def mail():return m.QueuedMail(Queue(),SimpleNamespace(send=lambda *a:a))
def entry():return {"sender":"a@example.com","recipient":"b@example.com","subject":"Hi","body":"Hello"}

def test_validate_header():
    with pytest.raises(ValueError):mail().validate_header("a\r\nb")

def test_prepare():
    assert mail().prepare(**entry())==entry()

def test_payload_size():
    assert mail().payload_size(entry())>5

def test_prepare_batch():
    with pytest.raises(ValueError):mail().prepare_batch([entry()],max_bytes=1)

def test_send_checked():
    assert mail().send_checked(**entry())==entry()

def test_send_transactional():
    with pytest.raises(RuntimeError):mail().send_transactional(**entry(),session=SimpleNamespace(in_transaction=lambda:False))

@pytest.fixture
def session():
    from pyweb.database import Database
    db=Database("sqlite://")
    try:
        with db.transaction() as active:
            yield active
    finally:db.dispose()

def test_send_batch(session):
    assert mail().send_batch([entry()],session=session)==(entry(),)

def test_batch_summary():
    assert mail().batch_summary([entry()])["count"]==1

def test_deliver_checked():
    assert mail().deliver_checked(entry())[-1]=="Hello"

def test_send_batch_report(session):
    report=mail().send_batch_report([entry()],session=session)
    assert report["count"]==1
    assert report["results"]==(entry(),)

def test_batch_dispatch_failure_rolls_back_savepoint():
    from pyweb.database import Database
    from pyweb.queue import Queue as RealQueue,Job
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    try:
        queue=RealQueue(db)
        service=m.QueuedMail(queue,SimpleNamespace(send=lambda *a:a))
        dispatch=queue.dispatch
        calls=[]
        def fail_second(name,payload,**kwargs):
            calls.append(payload)
            if len(calls)==2:
                raise RuntimeError("dispatch failed")
            return dispatch(name,payload,**kwargs)
        with db.transaction() as active:
            from unittest.mock import patch
            with patch.object(RealQueue,"dispatch",lambda self,*a,**kw:fail_second(*a,**kw)):
                with pytest.raises(RuntimeError,match="dispatch failed"):
                    service.send_batch([entry(),entry()],session=active)
            assert Job.query(active).count()==0
            service.send_batch([entry()],session=active)
            assert Job.query(active).count()==1
    finally:db.dispose()
