import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_aside import AsyncCacheAside


def test_isolation_and_missing():
    async def run():
        c = AsyncLocalCache()
        marker = object()
        assert await c.get("key", marker) is marker
        value = {"items": [1]}
        await c.put("key", value)
        value["items"].append(2)
        saved = await c.get("key")
        assert saved == {"items": [1]}
        saved["items"].append(3)
        assert await c.get("key") == {"items": [1]}
    asyncio.run(run())


def test_expiry_and_ttl():
    async def run():
        now = [10.]
        c = AsyncLocalCache(clock=lambda: now[0])
        await c.put("key", None, 2)
        assert await c.ttl("key") == 2
        now[0] = 12.
        assert await c.get("key", "missing") == "missing"
        assert await c.ttl("key") is None
        assert (await c.statistics())["items"] == 0
    asyncio.run(run())


def test_atomic_add():
    async def run():
        c = AsyncLocalCache()
        values = await asyncio.gather(*(c.add("same", n) for n in range(20)))
        assert sum(values) == 1
    asyncio.run(run())


def test_atomic_pull_and_forget():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", 1)
        assert await c.pull("a") == 1
        assert not await c.forget("a")
        assert await c.pull("a", 2) == 2
    asyncio.run(run())


def test_compare_exchange():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", {"x": 1})
        assert not await c.compare_exchange("a", {"x": 2}, 3)
        assert await c.compare_exchange("a", {"x": 1}, 3)
        assert await c.get("a") == 3
    asyncio.run(run())


def test_dual_capacity_lru():
    async def run():
        c = AsyncLocalCache(max_items=2, max_bytes=6, max_value_bytes=6)
        await c.put("a", "1")
        await c.put("b", "2")
        await c.get("a")
        await c.put("c", "3")
        assert await c.get("b") is None
        assert (await c.statistics())["value_bytes"] == 6
    asyncio.run(run())


def test_batch_preflight_and_publication():
    async def run():
        c = AsyncLocalCache(max_items=3, max_bytes=10, max_value_bytes=5)
        with pytest.raises(ValueError):
            await c.put_many({"a": 1, "b": "longer"})
        assert (await c.statistics())["items"] == 0
        assert await c.put_many({"a": 1, "b": 2}) == 2
        assert await c.get("a") == 1
    asyncio.run(run())


def test_invalid_values():
    async def run():
        c = AsyncLocalCache()
        with pytest.raises(ValueError):
            await c.put("x", float("nan"))
        with pytest.raises(ValueError):
            await c.put("x", 1, True)
    asyncio.run(run())


def test_cache_aside_integration():
    async def run():
        c = AsyncCacheAside(AsyncLocalCache())
        calls = []
        async def load():
            calls.append(1)
            return None
        assert await c.remember("a", load) is None
        assert await c.remember("a", load) is None
        assert calls == [1]
    asyncio.run(run())


def test_close_rejects_operations():
    async def run():
        c = AsyncLocalCache()
        await c.put("a", 1)
        await c.close()
        with pytest.raises(RuntimeError):
            await c.get("a")
    asyncio.run(run())
