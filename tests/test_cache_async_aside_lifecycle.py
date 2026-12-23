import asyncio
import pytest
from pyweb.cache_async_aside import AsyncCacheAside


class Backend:
    def __init__(self):
        self.values = {}

    async def get(self,key,default):
        return self.values.get(key,default)

    async def put(self,key,value,ttl):
        self.values[key]=value

    async def forget(self,key):
        self.values.pop(key,None)


def test_configuration():
    for options in ({"max_operations":0},{"max_waiters_per_key":True}):
        with pytest.raises(ValueError):
            AsyncCacheAside(Backend(),**options)


def test_initial_lifecycle():
    c=AsyncCacheAside(Backend())
    assert c.lifecycle()["accepting"]
    assert c.lifecycle()["active_operations"]==0


def test_global_budget():
    async def run():
        c=AsyncCacheAside(Backend(),max_operations=1)
        async with c.key_scope("a"):
            with pytest.raises(OverflowError):
                await c.get("b")
            assert c.lifecycle()["rejected"]==1
        assert c.lifecycle()["active_operations"]==0
    asyncio.run(run())


def test_per_key_budget():
    async def run():
        c=AsyncCacheAside(Backend(),max_waiters_per_key=1)
        async with c.key_scope("a"):
            with pytest.raises(OverflowError):
                await asyncio.create_task(c.get("a"))
        assert c.lifecycle()["active_keys"]==0
    asyncio.run(run())


def test_cancelled_waiter_releases_capacity():
    async def run():
        c=AsyncCacheAside(Backend(),max_operations=2)
        async with c.key_scope("a"):
            task=asyncio.create_task(c.get("a"))
            await asyncio.sleep(0)
            assert c.lifecycle()["active_operations"]==2
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert c.lifecycle()["active_operations"]==1
        assert c.lifecycle()["active_operations"]==0
    asyncio.run(run())


def test_graceful_close():
    async def run():
        c=AsyncCacheAside(Backend())
        started=asyncio.Event()
        release=asyncio.Event()
        async def work():
            async with c.key_scope("a"):
                started.set()
                await release.wait()
        task=asyncio.create_task(work())
        await started.wait()
        close=asyncio.create_task(c.close())
        await asyncio.sleep(0)
        assert not c.lifecycle()["accepting"]
        with pytest.raises(RuntimeError):
            await c.get("new")
        release.set()
        await task
        await close
        assert c.lifecycle()["active_operations"]==0
    asyncio.run(run())


def test_drain_timeout_and_retry():
    async def run():
        c=AsyncCacheAside(Backend())
        release=asyncio.Event()
        async def work():
            async with c.key_scope("a"):
                await release.wait()
        task=asyncio.create_task(work())
        await asyncio.sleep(0)
        with pytest.raises(TimeoutError):
            await c.close(timeout=.001)
        assert not c.lifecycle()["accepting"]
        release.set()
        await task
        await c.close()
    asyncio.run(run())


def test_self_drain_rejected():
    async def run():
        c=AsyncCacheAside(Backend())
        async with c.key_scope("a"):
            with pytest.raises(RuntimeError):
                await c.close()
        assert c.lifecycle()["accepting"]
    asyncio.run(run())


def test_idle_wait_nonclosing():
    async def run():
        c=AsyncCacheAside(Backend())
        await c.wait_idle(timeout=.1)
        assert c.lifecycle()["accepting"]
        with pytest.raises(ValueError):
            await c.close(timeout=0)
        assert c.lifecycle()["accepting"]
    asyncio.run(run())


def test_close_idempotent_backend_untouched():
    async def run():
        backend=Backend()
        c=AsyncCacheAside(backend)
        await c.put("a",1)
        await c.close()
        await c.close()
        assert backend.values=={"a":1}
        assert not c.lifecycle()["accepting"]
    asyncio.run(run())
