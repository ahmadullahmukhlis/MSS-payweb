import pytest
from contextlib import contextmanager
from types import SimpleNamespace as N
from sqlalchemy.exc import DBAPIError
from pyweb.database_connection_transaction_retry import *
class Conflict(Exception):sqlstate="40001"
def error():return DBAPIError("query",{},Conflict())
class DB:
    engine=N(dialect=N(name="postgresql"))
    def __init__(self):self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        yield self
def test_policy():
    with pytest.raises(ValueError):transaction_retry_policy(attempts=0)
def test_state():assert transaction_sqlstate(error())=="40001"
def test_retryable():assert transaction_retryable(error()) and not transaction_retryable(ValueError())
def test_delay():assert transaction_delay(transaction_retry_policy(base=1,cap=2),2,random_value=.5)==1
def test_schedule():assert transaction_retry_schedule(transaction_retry_policy(base=1,cap=2))==(1,2)
def test_event():assert transaction_retry_event(1,error(),.1)["sqlstate"]=="40001"
def test_retry():
    db=DB();events=[]
    def callback(s):
        if s.calls==1:raise error()
        return 42
    assert retry_transaction_checked(db,callback,pause=lambda _:None,random=lambda:0,observe=events.append)==42
    assert len(events)==1
def test_hooks():
    db=DB();seen=[]
    def callback(s,h):
        h.defer_call("a",seen.append,s.calls)
        if s.calls==1:raise error()
        return 42
    assert retry_transaction_with_hooks(db,callback,pause=lambda _:None)==42 and seen==[2]
def test_auth():
    with pytest.raises(PermissionError):retry_transaction_authorized(DB(),lambda _:1,actor=None,authorize=lambda _:True)
def test_factory():assert retry_transaction_factory(DB())(lambda _:1)==1
