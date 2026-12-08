from contextlib import contextmanager
from types import SimpleNamespace
from sqlalchemy.exc import DBAPIError
from pyweb.database_connection_transaction_retry import run_transaction
def test_retry():
    class Failure(Exception):sqlstate="40001"
    class Database:
        engine=SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))
        @contextmanager
        def transaction(self):yield object()
    calls=[]
    def work(session):
        calls.append(session)
        if len(calls)==1:raise DBAPIError("statement",{},Failure())
        return 42
    assert run_transaction(Database(),work,sleep=lambda _:None)==42
    assert len(calls)==2 and calls[0] is not calls[1]
