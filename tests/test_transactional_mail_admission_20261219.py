import pytest
from pyweb import mail_transactional_queue as m
from types import SimpleNamespace
def mail():
    q=SimpleNamespace(register=lambda *a:None,dispatch=lambda n,p,**kw:p)
    return m.QueuedMail(q,SimpleNamespace(send=lambda *a:a))
def entry():return {"sender":"a@example.com","recipient":"b@example.com","subject":"Hello","body":"Message"}

def test_validate_header():
    with pytest.raises(ValueError):m.validate_header("x\nBcc: y")

def test_validate_body():
    with pytest.raises(ValueError):m.validate_body("é",max_bytes=1)

def test_prepare_message():
    assert m.prepare_message(**entry())==entry()

def test_message_bytes():
    assert m.message_bytes(entry())>len(entry()["body"])

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch([entry()],max_total=1)

def test_batch_report():
    assert m.batch_report([entry()])["count"]==1

def test_send_checked():
    assert m.send_checked(mail(),entry())==entry()

def test_send_authorized():
    with pytest.raises(PermissionError):m.send_authorized(mail(),entry(),actor=1,authorize=lambda *a:False)

def test_send_batch():
    from pyweb.database import Database
    db=Database("sqlite://")
    try:
        with db.transaction() as session:
            assert m.send_batch(mail(),[entry()],session=session,actor=1,authorize=lambda *a:True)==(entry(),)
    finally:db.dispose()

def test_deliver_checked():
    assert m.deliver_checked(mail(),entry())[-1]=="Message"
