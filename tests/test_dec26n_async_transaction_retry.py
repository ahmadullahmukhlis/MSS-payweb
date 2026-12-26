import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy.exc import DBAPIError
from pyweb.database_async_retry import AsyncTransactionRetry

class Failure(Exception):
    def __init__(self,code):self.sqlstate=code

def error(code="40001",invalidated=False):
    return DBAPIError("private",{},Failure(code),connection_invalidated=invalidated)

class Factory:
    def __init__(self,dialect="postgresql"):
        self.calls=0;self.rollbacks=0;self.commits=0;self.dialect=dialect
    @asynccontextmanager
    async def __call__(self):
        self.calls+=1
        tx=SimpleNamespace(is_active=True)
        @asynccontextmanager
        async def begin():
            try:yield
            except BaseException:self.rollbacks+=1;raise
            else:self.commits+=1
        yield SimpleNamespace(begin=begin,get_transaction=lambda:tx,get_bind=lambda:SimpleNamespace(dialect=SimpleNamespace(name=self.dialect)))

async def ok(session):return 1
async def pause(seconds):pass

def run(policy,factory,cb,**options):
    return asyncio.run(policy.run(factory,cb,**{"dialect":factory.dialect,"replay_safe":True,"pause":pause,"jitter":lambda:1,**options}))

def test_retry_and_rollback():
    f=Factory()
    async def cb(session):
        if f.calls==1:raise error()
        return 7
    assert run(AsyncTransactionRetry(),f,cb)==7
    assert (f.calls,f.rollbacks,f.commits)==(2,1,1)

def test_explicit_replay():
    f=Factory()
    with pytest.raises(ValueError):run(AsyncTransactionRetry(),f,ok,replay_safe=False)
    assert f.calls==0

def test_nonretryable():
    f=Factory()
    async def cb(session):raise error("23505")
    with pytest.raises(DBAPIError):run(AsyncTransactionRetry(),f,cb)
    assert f.calls==1

def test_disconnect():
    f=Factory()
    async def cb(session):raise error(invalidated=True)
    with pytest.raises(DBAPIError):run(AsyncTransactionRetry(),f,cb)
    assert f.calls==1

def test_attempt_limit():
    f=Factory()
    async def cb(session):raise error()
    with pytest.raises(DBAPIError):run(AsyncTransactionRetry(attempts=2),f,cb)
    assert f.calls==2

def test_wait_budget():
    f=Factory()
    async def cb(session):raise error()
    with pytest.raises(DBAPIError):run(AsyncTransactionRetry(maximum_wait=0),f,cb)
    assert f.calls==1

def test_lock_policy():
    f=Factory()
    async def cb(session):
        if f.calls==1:raise error("55P03")
        return 1
    assert run(AsyncTransactionRetry(retry_lock_unavailable=True),f,cb)==1

def test_observer():
    f=Factory();events=[]
    async def cb(session):
        if f.calls==1:raise error("40P01")
        return 1
    run(AsyncTransactionRetry(),f,cb,observe=events.append,jitter=lambda:.5)
    assert events==[{"attempt":1,"reason":"deadlock","delay":.025}]

def test_dialect_mismatch():
    with pytest.raises(ValueError):run(AsyncTransactionRetry(),Factory(),ok,dialect="mysql")

def test_authorization():
    f=Factory()
    async def deny(actor):return False
    with pytest.raises(PermissionError):
        asyncio.run(AsyncTransactionRetry().authorized(f,ok,actor="a",authorize=deny,dialect="postgresql",replay_safe=True))
    assert f.calls==0
