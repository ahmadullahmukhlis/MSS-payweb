import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb.transaction_savepoints import *
@pytest.fixture
def engine():
    e=create_engine("sqlite://")
    with e.begin() as c: c.exec_driver_sql("CREATE TABLE items (id INTEGER PRIMARY KEY)")
    yield e
    e.dispose()
@pytest.fixture
def session(engine):
    with Session(engine) as s,s.begin(): yield s
def insert(i):
    def write(s):
        s.execute(text("INSERT INTO items(id) VALUES (:id)"),{"id":i})
        return i
    return write
def test_outer(engine):
    with Session(engine) as s:
        with pytest.raises(RuntimeError): require_outer_transaction(s)
def test_parent_rollback(engine):
    with Session(engine) as s:
        s.begin();ensure_savepoint_parent(s)
        assert attempt(s,insert(1))==(True,1)
        s.rollback()
    with engine.connect() as c: assert c.scalar(text("SELECT count(*) FROM items"))==0
def test_errors():
    with pytest.raises(ValueError): validate_recoverable_errors(())
def test_value(session):
    insert(1)(session)
    assert attempt_value(session,insert(1),default="duplicate")=="duplicate"
def test_required(session):
    insert(1)(session)
    with pytest.raises(RuntimeError): attempt_required(session,insert(1))
def test_batch(session):
    assert attempt_batch(session,[insert(1),insert(1),insert(2)])==((True,1),(False,None),(True,2))
def test_report(session):
    assert attempt_batch_report(session,[insert(1),insert(1)])["failed"]==1
def test_first(session):
    insert(1)(session)
    assert attempt_first_success(session,[insert(1),insert(2)])=={"index":1,"value":2}
def test_atomic(session):
    assert attempt_atomic_batch(session,[insert(1),insert(1)])==(False,None)
    assert session.scalar(text("SELECT count(*) FROM items"))==0
def test_observer(session):
    calls=[]
    assert attempt_with_observer(session,insert(1),calls.append)==(True,1)
    assert calls==[True]

def test_actual_first_write_rollback(engine):
    with Session(engine) as s:
        s.begin()
        assert attempt(s,insert(1))==(True,1)
        s.rollback()
    with engine.connect() as c: assert c.scalar(text("SELECT count(*) FROM items"))==0
