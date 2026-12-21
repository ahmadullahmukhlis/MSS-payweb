from sqlalchemy.exc import DBAPIError
from contextlib import contextmanager
from types import SimpleNamespace

def err(code):
    e=Exception('database error');e.sqlstate=code
    return DBAPIError(None,None,e)

class FakeDB:
    engine=SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))
    @contextmanager
    def transaction(self): yield 7

from pyweb.database_transaction_retry_classification import retryable_transaction_error, retry_delay, retry_schedule, retry_wait_budget, retry_decision_for_dialect, retry_budget_decision, mysql_error_number, is_lock_unavailable, retryable_for_dialect, run_retry_transaction

def test_retryable_transaction_error():
    assert retryable_transaction_error(err('40001'))


def test_retry_delay():
    assert retry_delay(3,base=.1)==.4


def test_retry_schedule():
    assert retry_schedule(3)==(.05,.1)


def test_retry_wait_budget():
    assert retry_wait_budget(2)==.05


def test_retry_decision_for_dialect():
    assert retry_decision_for_dialect(err('40001'),'postgresql',attempt=1,max_attempts=2)['retry']


def test_retry_budget_decision():
    assert not retry_budget_decision(err('40001'),'postgresql',attempt=1,max_attempts=2,spent=0,maximum_wait=0)['retry']


def test_mysql_error_number():
    assert mysql_error_number(DBAPIError(None,None,Exception(1213)))==1213


def test_is_lock_unavailable():
    assert is_lock_unavailable(err('55P03'))


def test_retryable_for_dialect():
    assert not retryable_for_dialect(err('40001'),'sqlite')


def test_run_retry_transaction():
    assert run_retry_transaction(FakeDB(),lambda s:s)==7
