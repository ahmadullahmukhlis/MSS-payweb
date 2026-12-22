import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from contextlib import contextmanager
from pyweb.orm_query_savepoint import *
@pytest.fixture
def session():
    e=create_engine("sqlite://")
    with e.begin() as c:c.execute(text("CREATE TABLE entries (id INTEGER PRIMARY KEY)"))
    with Session(e) as s,s.begin():
        s.execute(text("INSERT INTO entries VALUES (1)"))
        yield s
    e.dispose()
def insert(i):return lambda s:s.execute(text("INSERT INTO entries VALUES (:id)"),{"id":i}).rowcount
def test_policy():
    with pytest.raises(ValueError):savepoint_policy(maximum=0)
def test_operations():
    with pytest.raises(ValueError):savepoint_operations([("a",insert(2)),("a",insert(3))])
def test_checked(session):assert savepoint_checked(session,insert(2))==1
def test_attempt(session):assert savepoint_attempt(session,insert(1),recover=(IntegrityError,))["ok"] is False
def test_batch(session):
    r=savepoint_batch(session,[("a",insert(1)),("b",insert(2))],recover=(IntegrityError,))
    assert not r["a"]["ok"] and r["b"]["ok"]
def test_summary():assert savepoint_batch_summary({"a":{"ok":True}})["completed"]==("a",)
def test_retry(session):
    r={"a":{"ok":False,"error":"IntegrityError"}}
    assert savepoint_retry_failed(session,[("a",insert(2))],r)["a"]["ok"]
def test_complete():
    with pytest.raises(RuntimeError):savepoint_require_complete({"a":{"ok":False}})
def test_authorized(session):
    with pytest.raises(PermissionError):savepoint_authorized_batch(session,[("a",insert(2))],actor=None,authorize=lambda *_:True)
def test_transaction(session):
    class DB:
        @contextmanager
        def transaction(self):yield session
    assert savepoint_transaction_batch(DB(),[("a",insert(2))],require_complete=True)["a"]["ok"]
