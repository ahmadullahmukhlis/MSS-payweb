import pytest
from pyweb import database_transaction_retry_classification as m
from sqlalchemy.exc import DBAPIError
class Original(Exception):
    def __init__(self,state):self.sqlstate=state
def error(state,invalidated=False):return DBAPIError("select 1",{},Original(state),connection_invalidated=invalidated)

def test_sqlstate():
    assert m.sqlstate(error("40001"))=="40001"

def test_sqlstate_class():
    assert m.sqlstate_class(error("23505"))=="23"

def test_serialization_failure():
    assert m.serialization_failure(error("40001"))

def test_deadlock_failure():
    assert m.deadlock_failure(error("40P01"))

def test_integrity_failure():
    assert m.integrity_failure(error("23505"))

def test_connection_failure():
    assert m.connection_failure(error("08006"))

def test_error_category():
    assert m.error_category(error("40001",True))=="connection"

def test_retry_decision():
    assert not m.retry_decision(error("40001"),attempt=3,max_attempts=3)["retry"]

def test_retry_report():
    assert m.retry_report(error("40P01"))["retryable"]

def test_require_retryable():
    with pytest.raises(DBAPIError):
        m.require_retryable(error("23505"))
