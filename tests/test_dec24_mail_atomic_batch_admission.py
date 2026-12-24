from contextlib import contextmanager
import pytest
from pyweb.mail_transactional_queue import QueuedMail,send_batch,send_authorized

def message(subject):
    return {"sender":"sender@example.com","recipient":"recipient@example.com",
            "subject":subject,"body":"hello"}

class Session:
    def __init__(self):
        self.rows=[]
    def in_transaction(self):
        return True
    @contextmanager
    def begin_nested(self):
        start=len(self.rows)
        try:
            yield
        except BaseException:
            del self.rows[start:]
            raise

class Queue:
    def register(self,*args):
        pass
    def dispatch(self,name,row,*,session):
        if row["subject"]=="fail":
            raise RuntimeError("write failed")
        session.rows.append(row)
        return len(session.rows)

def test_class_batch_failure_rolls_back():
    session=Session()
    session.rows.append("previous")
    mail=QueuedMail(Queue(),None)
    with pytest.raises(RuntimeError):
        mail.send_batch([message("first"),message("fail")],session=session)
    assert session.rows==["previous"]

def test_batch_report_matches_inserted_rows():
    session=Session()
    mail=QueuedMail(Queue(),None)
    rows=[message("first"),message("second")]
    report=mail.send_batch_report(rows,session=session)
    assert report["results"]==(1,2)
    assert report["bytes"]==sum(mail.payload_size(row) for row in session.rows)
    assert report["count"]==2

def test_authorized_batch_failure_rolls_back():
    session=Session()
    mail=QueuedMail(Queue(),None)
    with pytest.raises(RuntimeError):
        send_batch(mail,[message("first"),message("fail")],session=session,actor="u",authorize=lambda *a:True)
    assert session.rows==[]

def test_async_authorizer_rejected():
    async def authorize(*args):
        return True
    session=Session()
    with pytest.raises(TypeError):
        send_authorized(QueuedMail(Queue(),None),message("first"),session=session,actor="u",authorize=authorize)
    assert session.rows==[]

def test_batch_denied_before_dispatch():
    session=Session()
    with pytest.raises(PermissionError):
        send_batch(QueuedMail(Queue(),None),[message("first")],session=session,actor="u",authorize=lambda *a:False)
    assert session.rows==[]
