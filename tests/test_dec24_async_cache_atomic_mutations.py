import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache

def test_atomic_counter_concurrency_and_ttl():
    async def run():
        now=[0]
        cache=AsyncLocalCache(clock=lambda:now[0])
        await cache.put("counter",0,ttl=10)
        now[0]=2
        await asyncio.gather(*(cache.increment("counter") for _ in range(100)))
        assert await cache.get("counter")==100
        assert await cache.ttl("counter")==8
        assert await cache.decrement("counter",5)==95
        now[0]=10
        assert await cache.get("counter") is None
        assert await cache.increment("counter",2,initial=3,ttl=4)==5
        assert await cache.ttl("counter")==4
    asyncio.run(run())

def test_counter_failure_does_not_mutate():
    async def run():
        cache=AsyncLocalCache()
        await cache.put("bad",True)
        with pytest.raises(TypeError):
            await cache.increment("bad")
        assert await cache.get("bad") is True
        await cache.put("large",2**63-1)
        with pytest.raises(OverflowError):
            await cache.increment("large")
        assert await cache.get("large")==2**63-1
    asyncio.run(run())

def test_replace_only_live_entries():
    async def run():
        now=[0]
        cache=AsyncLocalCache(clock=lambda:now[0])
        assert not await cache.replace("missing",1)
        await cache.put("key",1,ttl=1)
        assert await cache.replace("key",2,ttl=2)
        now[0]=2
        assert not await cache.replace("key",3)
    asyncio.run(run())

def test_bulk_remove_prevalidation_and_accounting():
    async def run():
        cache=AsyncLocalCache()
        await cache.put_many({"a":1,"b":2})
        with pytest.raises(ValueError):
            await cache.forget_many(["a","a"])
        assert await cache.get("a")==1
        assert await cache.forget_many(["a","missing"])=={"a":True,"missing":False}
        assert (await cache.statistics())["items"]==1
        assert await cache.get("b")==2
    asyncio.run(run())

def test_reversed_clock_rejected():
    async def run():
        now=[2]
        cache=AsyncLocalCache(clock=lambda:now[0])
        await cache.put("key",1)
        now[0]=1
        with pytest.raises(ValueError,match="clock"):
            await cache.get("key")
    asyncio.run(run())
