from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy.exc import DBAPIError
from pyweb.orm_transaction_retry import transact,transact_observed
from pyweb.database_connection_transaction_retry import run_transaction,retry_transaction_checked
from pyweb.database_transactions import retry_transaction

class Conflict(Exception):
    sqlstate="40001"

class DB:
    engine=SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))
    def __init__(self):self.attempts=0;self.commits=0;self.rollbacks=0
    @contextmanager
    def transaction(self):
        self.attempts+=1
        try:yield object()
        except BaseException:self.rollbacks+=1;raise
        else:self.commits+=1

RUNNERS=[
    lambda db,fn:transact(db,fn,sleep=lambda _:None),
    lambda db,fn:transact_observed(db,fn,{"attempts":3},sleep=lambda _:None),
    lambda db,fn:run_transaction(db,fn,sleep=lambda _:None),
    lambda db,fn:retry_transaction_checked(db,fn,pause=lambda _:None),
    retry_transaction,
]

@pytest.mark.parametrize("runner",RUNNERS)
def test_invalidated_connections_are_not_retried(runner):
    db=DB()
    def work(session):
        raise DBAPIError("statement",{},Conflict(),connection_invalidated=True)
    with pytest.raises(DBAPIError):runner(db,work)
    assert (db.attempts,db.rollbacks,db.commits)==(1,1,0)

@pytest.mark.parametrize("runner",RUNNERS)
def test_known_conflict_retries_fresh_transaction(runner):
    db=DB()
    def work(session):
        if db.attempts==1:raise DBAPIError("statement",{},Conflict())
        return 42
    assert runner(db,work)==42
    assert (db.attempts,db.rollbacks,db.commits)==(2,1,1)

@pytest.mark.parametrize("runner",RUNNERS)
def test_async_callback_cannot_silently_commit(runner):
    db=DB()
    async def work(session):return 42
    with pytest.raises(TypeError):runner(db,work)
    assert db.commits==0 and db.rollbacks==1

@pytest.mark.parametrize("delay",[True,float("nan"),float("inf"),-1])
def test_retry_delay_validated(delay):
    with pytest.raises(ValueError):transact(DB(),lambda _:42,delay=delay)
