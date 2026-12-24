import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache


def test_add_all():
    async def run():
        c=AsyncLocalCache()
        assert await c.add_many({"a":None,"b":2})
        assert await c.get_many(["a","b"])=={"a":None,"b":2}
    asyncio.run(run())


def test_add_conflict():
    async def run():
        c=AsyncLocalCache()
        await c.put("a",1)
        assert not await c.add_many({"a":2,"b":3})
        assert await c.get_many(["a","b"])=={"a":1}
    asyncio.run(run())


def test_concurrent_add_single_winner():
    async def run():
        c=AsyncLocalCache()
        assert sum(await asyncio.gather(*(c.add_many({"a":i,"b":i}) for i in range(10))))==1
        rows=await c.get_many(["a","b"])
        assert rows["a"]==rows["b"]
    asyncio.run(run())


def test_add_batch_budget_preflight():
    async def run():
        c=AsyncLocalCache(max_bytes=6,max_value_bytes=6)
        with pytest.raises(ValueError):
            await c.add_many({"a":"abc","b":"abc"})
        assert (await c.statistics())["items"]==0
    asyncio.run(run())


def test_pull_all_required():
    async def run():
        c=AsyncLocalCache()
        await c.put("a",None)
        assert await c.pull_many(["a","b"],require_all=True) is None
        assert await c.pull_many(["a"])=={"a":None}
        assert await c.pull_many(["a"])=={}
    asyncio.run(run())


def test_pull_selection_validation():
    async def run():
        c=AsyncLocalCache()
        await c.put("a",1)
        with pytest.raises(ValueError):
            await c.pull_many(["a","a"])
        assert await c.get("a")==1
    asyncio.run(run())


def test_increment_existing_and_new():
    async def run():
        clock=[0]
        c=AsyncLocalCache(clock=lambda:clock[0])
        await c.put("a",3,10)
        clock[0]=2
        assert await c.increment_many({"a":-2,"b":2},initial=5,ttl=20)=={"a":1,"b":7}
        assert await c.ttl("a")==8
        assert await c.ttl("b")==20
    asyncio.run(run())


def test_counter_batch_rollback_on_type():
    async def run():
        c=AsyncLocalCache()
        await c.put_many({"a":1,"b":True})
        with pytest.raises(TypeError):
            await c.increment_many({"a":2,"b":3})
        assert await c.get("a")==1
    asyncio.run(run())


def test_counter_batch_rollback_on_overflow():
    async def run():
        c=AsyncLocalCache()
        await c.put_many({"a":1,"b":2**63-1})
        with pytest.raises(OverflowError):
            await c.increment_many({"a":1,"b":1})
        assert await c.get("a")==1
    asyncio.run(run())


def test_peek_does_not_change_recency():
    async def run():
        c=AsyncLocalCache(max_items=2)
        await c.put_many({"a":1,"b":2})
        assert await c.peek_many(["a","missing"])=={"a":1}
        await c.put("c",3)
        assert await c.get("a") is None
    asyncio.run(run())
