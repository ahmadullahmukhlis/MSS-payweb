import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import (async_database_factory,async_transaction,async_savepoint,
    async_savepoint_scope,async_savepoint_batch,async_savepoint_authorized,async_savepoint_timeout)
from pyweb.database_async_commit_hooks import async_commit_transaction

class Row(Model):
    __tablename__="dec26w_savepoint_rows"
    id:Mapped[int]=mapped_column(primary_key=True)

def scenario(check):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(lambda db:Row.__table__.create(db))
            await check(async_database_factory(engine))
        finally:await engine.dispose()
    asyncio.run(main())

async def insert(s,i=1):
    s.add(Row(id=i))
    return i

async def ids(s):
    return list((await s.scalars(select(Row.id).order_by(Row.id))).all())

def test_outer_rollback():
    async def check(f):
        with pytest.raises(ValueError):
            async with async_transaction(f) as s:
                await async_savepoint(s,insert)
                raise ValueError()
        async with async_transaction(f) as s:assert await ids(s)==[]
    scenario(check)

def test_success():
    async def check(f):
        async with async_transaction(f) as s:assert await async_savepoint(s,insert)==1
        async with async_transaction(f) as s:assert await ids(s)==[1]
    scenario(check)

def test_nested_rollback():
    async def check(f):
        async with async_transaction(f) as s:
            await async_savepoint(s,insert)
            with pytest.raises(ValueError):
                async with async_savepoint_scope(s):
                    await insert(s,2);await s.flush();raise ValueError()
            assert await ids(s)==[1]
    scenario(check)

def test_batch():
    async def check(f):
        async with async_transaction(f) as s:
            assert await async_savepoint_batch(s,[insert,lambda s:insert(s,2)])==(1,2)
        async with async_transaction(f) as s:assert await ids(s)==[1,2]
    scenario(check)

def test_batch_atomic():
    async def check(f):
        async def fail(s):raise ValueError()
        async with async_transaction(f) as s:
            with pytest.raises(ValueError):await async_savepoint_batch(s,[insert,fail])
            assert await ids(s)==[]
    scenario(check)

def test_denied():
    async def check(f):
        async with async_transaction(f) as s:
            with pytest.raises(PermissionError):await async_savepoint_authorized(s,insert,actor="a",authorize=lambda a:False)
            assert await ids(s)==[]
    scenario(check)

def test_async_authorization():
    async def check(f):
        async def allow(a):return a=="a"
        async with async_transaction(f) as s:
            assert await async_savepoint_authorized(s,insert,actor="a",authorize=allow)==1
    scenario(check)

def test_timeout_rollback():
    async def check(f):
        async def slow(s):
            await insert(s);await s.flush();await asyncio.sleep(10)
        async with async_transaction(f) as s:
            with pytest.raises(TimeoutError):await async_savepoint_timeout(s,slow,seconds=.01)
            assert await ids(s)==[]
    scenario(check)

def test_swallowed_timeout_rollback():
    async def check(f):
        async def slow(s):
            await insert(s);await s.flush()
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return 1
        async with async_transaction(f) as s:
            with pytest.raises(TimeoutError):await async_savepoint_timeout(s,slow,seconds=.01)
            assert await ids(s)==[]
    scenario(check)

def test_hooks_outer_rollback():
    async def check(f):
        async def after():pytest.fail("Rolled back hook")
        with pytest.raises(ValueError):
            async with async_commit_transaction(f) as (s,h):
                async with h.savepoint():
                    await insert(s);await s.flush();h.defer("event",after)
                raise ValueError()
        async with async_transaction(f) as s:assert await ids(s)==[]
    scenario(check)
