import pytest
from pyweb.database_transactions import *
from pyweb import Database
from types import SimpleNamespace
@pytest.fixture
def db():
    d=Database('sqlite://')
    try:yield d
    finally:d.engine.dispose()
@pytest.fixture
def s(db):
    with db.Session() as session:yield session

def test_transaction(db):
    assert transaction(db) is not None

def test_nested(s):
    assert nested(s) is not None

def test_flush(s):
    assert flush(s) is None

def test_rollback(s):
    assert rollback(s) is None

def test_is_active(s):
    assert is_active(s)

def test_in_transaction(s):
    assert not in_transaction(s)

def test_connection_dialect(s):
    assert connection_dialect(s)=='sqlite'

def test_isolation_level(s):
    assert isolation_level(s)=='SERIALIZABLE'

def test_execute_scalar(s):
    assert execute_scalar(s,text('SELECT :x'),{'x':2})==2

def test_execute_rows(s):
    assert execute_rows(s,text('SELECT 1 AS n'))==[{'n':1}]

def test_serialization_failure():
    assert serialization_failure(SimpleNamespace(sqlstate='40001'))

def test_retry_transaction(db):
    assert retry_transaction(db,lambda session:execute_scalar(session,text('SELECT 2')))==2
