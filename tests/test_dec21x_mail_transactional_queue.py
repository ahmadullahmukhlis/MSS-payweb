import pytest
from contextlib import nullcontext
from pyweb.mail_transactional_queue import *
M={"sender":"a@example.com","recipient":"b@example.com","subject":"Hi","body":"Hello"}
def row():return mail_schedule_entry(M,1)
def allow(*_):return True
class S:
    def in_transaction(self):return True
    def begin_nested(self):return nullcontext()
class Mail:
    def send(self,**kwargs):return kwargs["delay"]
def test_entry():
    with pytest.raises(ValueError):mail_schedule_entry(M,-1)
def test_plan():assert mail_schedule_plan([row()])==(row(),)
def test_auth():
    with pytest.raises(PermissionError):mail_schedule_authorize([row()],None,allow)
def test_digest():assert len(mail_schedule_digest([row()]))==64
def test_report():assert mail_schedule_report([row()])["delayed"]==1
def test_dispatch():assert mail_schedule_dispatch(Mail(),[row()],session=S(),actor=1,authorize=allow)==(1,)
def test_confirmed():
    with pytest.raises(ValueError):mail_schedule_confirmed(Mail(),[row()],session=S(),actor=1,authorize=allow,expected="0"*64)
def test_transaction():
    class DB:
        def transaction(self):return nullcontext(S())
    assert mail_schedule_transaction(DB(),Mail(),[row()],actor=1,authorize=allow)==(1,)
def test_select():assert mail_schedule_select([row()],["other"])==()
def test_unique():assert mail_schedule_unique([row(),row()])==(row(),)
