import asyncio
import pytest
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from pyweb.orm_transaction_retry import transact_async_observed,retry_policy

class Conflict(Exception):
    sqlstate="40001"

def test_async_retry_new_session(monkeypatch):
    from pyweb import orm_transaction_retry as retry
    from contextlib import asynccontextmanager
    sessions=[]
    class Fake(AsyncSession):
        @asynccontextmanager
        async def begin(self):yield
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
    def factory():
        session=Fake()
        sessions.append(session)
        return session
    async def operation(session):
        if len(sessions)==1:raise DBAPIError("select",{},Conflict())
        return 42
    monkeypatch.setattr(retry,"retry_is_transient",lambda exc:not exc.connection_invalidated)
    reports=[]
    delays=[]
    assert asyncio.run(transact_async_observed(factory,operation,retry_policy(),observe=reports.append,sleep=delays.append))==42
    assert len(sessions)==2 and sessions[0] is not sessions[1]
    assert delays==[.05] and reports[0]["retry"]
