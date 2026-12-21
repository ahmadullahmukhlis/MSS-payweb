import pytest
from contextlib import contextmanager
from types import SimpleNamespace as N
from pyweb import database_postgres_notification as n
class S:
    def __init__(self): self.calls=[]
    def in_transaction(self): return True
    def get_bind(self): return N(dialect=N(name="postgresql"))
    def execute(self,stmt,params): self.calls.append(params)
def test_channel():
    with pytest.raises(ValueError): n.notification_channel("a;b")
def test_encode(): assert n.notification_encode({"a":1})=='{"a":1}'
def test_decode():
    with pytest.raises(ValueError): n.notification_decode("NaN")
def test_envelope(): assert n.notification_envelope("created",{})["version"]==1
def test_parse(): assert n.notification_parse_envelope('{"event":"created","version":1,"payload":{}}')==n.notification_envelope("created",{})
def test_batch(): assert n.notification_batch([("a",1)])==(("a","1"),)
def test_notify():
    s=S()
    with pytest.raises(ValueError): n.notify_batch(s,[("a",1),("bad;",2)])
    assert s.calls==[]
def test_event(): assert n.notify_event(S(),"a","created",{})==1
def test_auth():
    with pytest.raises(PermissionError): n.notify_authorized(S(),[("a",1)],actor=1,authorize=lambda *a:False)
def test_transaction():
    class DB:
        @contextmanager
        def transaction(self): yield S()
    assert n.notify_transaction(DB(),[("a",1)])==1
