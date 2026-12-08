from contextlib import contextmanager
from sqlalchemy.exc import DBAPIError
from pyweb.orm_transaction_retry import transact

def test_retry():
    class Conflict(Exception): sqlstate="40001"
    class DB:
        @contextmanager
        def transaction(self): yield object()
    calls=[]
    def operation(session):
        calls.append(session)
        if len(calls)==1: raise DBAPIError("x",{},Conflict())
        return 42
    assert transact(DB(),operation,sleep=lambda _:None)==42
    assert len(calls)==2
