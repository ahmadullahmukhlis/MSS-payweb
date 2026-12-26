import asyncio
import pytest
from sqlalchemy import select
from pyweb.database_async_session import async_transaction
from test_dec26w_async_outbox_consumer import scenario,handler,Receipt

async def fail(s,i,p):
    await handler(s,i,p)
    if i==2:raise ValueError("private failure")

def test_isolated_failure():
    async def check(c,f):
        r=await c.run_settled()
        assert r["delivered"]==2 and r["failed"]==1
        assert [v["status"] for v in r["outcomes"]]==["delivered","failed","delivered"]
        assert r["outcomes"][1]["error_type"]=="ValueError"
        async with async_transaction(f) as s:assert [v.id for v in (await s.scalars(select(Receipt).order_by(Receipt.id))).all()]==[1,3]
        assert await c.backlog()=={"a":1,"b":0}
    scenario(check,{"a":fail,"b":handler})

def test_outer_rollback():
    async def check(c,f):
        with pytest.raises(RuntimeError):
            async with async_transaction(f) as s:
                assert (await c.consume_settled(s))["delivered"]==3
                raise RuntimeError()
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_continuation():
    async def check(c,f):
        a=await c.run_settled(limit=1)
        assert a["next_after"]==1
        b=await c.run_settled(after=1,limit=1)
        assert b["next_after"]==2 and b["outcomes"][0]["id"]==2
    scenario(check)

def test_deadline():
    async def slow(s,i,p):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:await handler(s,i,p)
    async def check(c,f):
        r=await c.run_settled(seconds=.01,deadline=1,names=["a"])
        assert r["failed"]==2 and all(v["error_type"]=="TimeoutError" for v in r["outcomes"])
        async with async_transaction(f) as s:assert not (await s.scalars(select(Receipt))).all()
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check,{"a":slow,"b":handler})

def test_budget_validation():
    async def check(c,f):
        with pytest.raises(ValueError):await c.run_settled(seconds=True)
        with pytest.raises(ValueError):await c.run_settled(limit=0)
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_denied_before_consume():
    async def check(c,f):
        with pytest.raises(PermissionError):await c.run_settled_authorized(actor="u",authorize=lambda a,n:n=="a")
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_authorized_subset():
    async def check(c,f):
        async def allow(a,n):return n=="b"
        assert (await c.run_settled_authorized(actor="u",authorize=allow,names=["b"]))["delivered"]==1
        assert await c.backlog()=={"a":2,"b":0}
    scenario(check)

def test_authorization_timeout():
    async def check(c,f):
        async def allow(*args):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return True
        with pytest.raises(TimeoutError):await c.run_settled_authorized(actor="u",authorize=allow,authorization_timeout=.01)
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check)

def test_status_counts():
    async def check(c,f):
        await c.run_settled(names=["a"])
        assert await c.status_counts()=={"a":{"pending":0,"delivered":2,"other":0},"b":{"pending":1,"delivered":0,"other":0}}
    scenario(check)

def test_cancellation():
    async def cancelled(*a):raise asyncio.CancelledError()
    async def check(c,f):
        with pytest.raises(asyncio.CancelledError):await c.run_settled()
        assert await c.backlog()=={"a":2,"b":1}
    scenario(check,{"a":cancelled,"b":handler})
