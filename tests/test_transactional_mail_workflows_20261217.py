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

def test_send_batch():
    assert mail().send_batch([entry()],session=SimpleNamespace(in_transaction=lambda:True))==(entry(),)

def test_batch_summary():
    assert mail().batch_summary([entry()])["count"]==1

def test_deliver_checked():
    assert mail().deliver_checked(entry())[-1]=="Hello"

def test_send_batch_report():
    assert mail().send_batch_report([entry()],session=SimpleNamespace(in_transaction=lambda:True))["count"]==1
