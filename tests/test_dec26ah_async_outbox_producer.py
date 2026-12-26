import asyncio
import json
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.event_outbox_dispatch import OutboxEvent
from pyweb.event_async_outbox_producer import AsyncOutboxProducer

def scenario(check,**options):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(lambda db:OutboxEvent.__table__.create(db))
            f=async_database_factory(engine)
            await check(AsyncOutboxProducer(f,**options),f)
        finally:await engine.dispose()
    asyncio.run(main())

async def rows(f):
    async with async_transaction(f) as s:return (await s.scalars(select(OutboxEvent).order_by(OutboxEvent.id))).all()

def test_single():
    async def check(p,f):
        async with async_transaction(f) as s:i=await p.enqueue(s,"order",{"id":1})
        assert [(r.id,r.name,json.loads(r.payload),r.delivered) for r in await rows(f)]==[(i,"order",{"id":1},0)]
    scenario(check)

def test_batch_order():
    async def check(p,f):
        ids=await p.run([("a",1),("b",2),("a",3)])
        assert [r.id for r in await rows(f)]==list(ids)
    scenario(check)

def test_outer_rollback():
    async def check(p,f):
        with pytest.raises(RuntimeError):
            async with async_transaction(f) as s:
                await p.enqueue_many(s,[("a",1),("b",2)])
                raise RuntimeError()
        assert not await rows(f)
    scenario(check)

def test_preview():
    async def check(p,f):
        r=p.preview([("a",1),("a",2),("b",3)])
        assert r=={"count":3,"bytes":3,"events":{"a":2,"b":1}}
        assert not await rows(f)
    scenario(check)

def test_authorized_preview():
    async def check(p,f):
        async def allow(a,n,v):return n=="a"
        assert (await p.preview_authorized([("a",1)],actor="u",authorize=allow))["count"]==1
        with pytest.raises(PermissionError):await p.preview_authorized([("b",1)],actor="u",authorize=allow)
        assert not await rows(f)
    scenario(check)

def test_full_preflight():
    async def check(p,f):
        with pytest.raises(PermissionError):
            async with async_transaction(f) as s:await p.enqueue_authorized(s,[("a",1),("b",2)],actor="u",authorize=lambda a,n,v:n=="a")
        assert not await rows(f)
    scenario(check)

def test_snapshot():
    async def check(p,f):
        payload={"x":[1]}
        def allow(a,n,v):v["x"].append(2);payload["x"].append(3);return True
        await p.run_authorized([("a",payload)],actor="u",authorize=allow)
        assert json.loads((await rows(f))[0].payload)=={"x":[1]}
    scenario(check)

def test_report():
    async def check(p,f):
        r=await p.run_report([("a",1)],actor="u",authorize=lambda *a:True)
        assert r["ids"]==((await rows(f))[0].id,) and r["count"]==1
        async with async_transaction(f) as s:assert (await p.enqueue_report(s,[("b",2)]))["events"]=={"b":1}
    scenario(check)

def test_budget():
    async def check(p,f):
        with pytest.raises(ValueError):await p.run([("a",1),("b",2)])
        with pytest.raises(ValueError):await p.run([("a","xxxxxxxx")])
        assert not await rows(f)
    scenario(check,maximum_events=1,maximum_bytes=4)

def test_admission_timeout():
    async def check(p,f):
        async def allow(*a):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return True
        with pytest.raises(TimeoutError):await p.run_authorized([("a",1)],actor="u",authorize=allow)
        assert not await rows(f)
    scenario(check,authorization_timeout=.01)
