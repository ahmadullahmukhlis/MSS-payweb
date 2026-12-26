import asyncio
import json
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.event_outbox_dispatch import OutboxEvent
from pyweb.event_async_outbox_consumer import AsyncOutboxConsumer

class Receipt(Model):
    __tablename__="dec26w_outbox_receipts"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]

async def handler(session,identity,payload):
    session.add(Receipt(id=identity,value=payload["value"]))

def scenario(check,handlers=None):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(lambda db:Model.metadata.create_all(db,tables=[OutboxEvent.__table__,Receipt.__table__]))
            f=async_database_factory(engine)
            async with async_transaction(f) as s:
                s.add_all([OutboxEvent(id=i,name="a" if i<3 else "b",payload=json.dumps({"value":i}),delivered=0) for i in range(1,4)])
            await check(AsyncOutboxConsumer(f,handlers or {"a":handler,"b":handler}),f)
        finally:await engine.dispose()
    asyncio.run(main())

def test_batch():
    async def check(c,f):
        assert await c.run()==(1,2,3)
        assert await c.require_empty()=={"a":0,"b":0}
        async with async_transaction(f) as s:assert len((await s.scalars(select(Receipt))).all())==3
    scenario(check)

def test_selection():
    async def check(c,f):
        assert await c.run(names=["b"])==(3,)
        assert await c.backlog()=={"a":2,"b":0}
    scenario(check)

def test_no_duplicate():
    async def check(c,f):
        await c.run()
        assert await c.run()==()
    scenario(check)

def test_inventory():
    async def check(c,f):
        async with async_transaction(f) as s:
            p=await c.inventory(s,limit=1)
            assert p=={"items":({"id":1,"name":"a"},),"next_after":1}
            assert (await c.inventory(s,after=1))["items"][0]["id"]==2
    scenario(check)

def test_one_wrong_name():
    async def check(c,f):
        async with async_transaction(f) as s:assert not await c.consume_one(s,1,"b")
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_rollback():
    async def fail(s,i,p):
        await handler(s,i,p)
        if i==2:raise ValueError("failure")
    async def check(c,f):
        async with async_transaction(f) as s:
            with pytest.raises(ValueError):await c.consume(s)
            assert not (await s.scalars(select(Receipt))).all()
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check,{"a":fail,"b":handler})

def test_authorization_preflight():
    async def check(c,f):
        with pytest.raises(PermissionError):await c.run_authorized(actor="admin",authorize=lambda a,n:n=="a")
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_async_authorize():
    async def check(c,f):
        async def allow(a,n):return a=="admin"
        assert await c.run_authorized(actor="admin",authorize=allow,names=["b"])==(3,)
    scenario(check)

def test_limit():
    async def check(c,f):
        assert await c.run(limit=1)==(1,)
        with pytest.raises(RuntimeError):await c.require_empty()
    scenario(check)

def test_outer_rollback():
    async def check(c,f):
        with pytest.raises(ValueError):
            async with async_transaction(f) as s:
                assert await c.consume_one(s,1,"a")
                raise ValueError()
        assert await c.backlog()=={"a":2,"b":1}
        async with async_transaction(f) as s:assert not (await s.scalars(select(Receipt))).all()
    scenario(check)
