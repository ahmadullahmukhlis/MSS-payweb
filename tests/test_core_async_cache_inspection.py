import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache


def test_has_null():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", None)
        assert await c.has("a")
        assert not await c.has("b")
    asyncio.run(run())


def test_ttl_many():
    async def run():
        now = [0]
        c = AsyncLocalCache(clock=lambda: now[0])
        await c.put("a", 1, ttl=10)
        now[0] = 3
        assert await c.ttl_many(["a", "b"]) == {"a":7, "b":None}
        with pytest.raises(ValueError):
            await c.ttl_many(["a","a"])
    asyncio.run(run())


def test_flush():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", 1)
        assert await c.flush() == 1
        assert (await c.statistics())["value_bytes"] == 0
    asyncio.run(run())


def test_evict_oldest():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", 1)
        await c.put("b", 2)
        await c.get("a")
        assert await c.evict_oldest(1) == ("b",)
        assert await c.has("a")
    asyncio.run(run())


def test_prune_expired():
    async def run():
        now = [0]
        c = AsyncLocalCache(clock=lambda:now[0])
        await c.put("a", 1, ttl=1)
        now[0] = 1
        assert await c.prune_expired() == 1
        assert await c.prune_expired() == 0
    asyncio.run(run())
