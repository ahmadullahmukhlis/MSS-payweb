import asyncio
import pytest
from pyweb.http_client_async_registry import AsyncHttpClients
from pyweb.http_client_async import AsyncServiceHttp


def test_recursive_resolution():
    async def run():
        r = AsyncHttpClients()
        await r.register("a", lambda: r.client("a"))
        with pytest.raises(RuntimeError, match="reenter"):
            await asyncio.wait_for(r.client("a"), 1)
        await r.shutdown()
    asyncio.run(run())


def test_child_task_reentry():
    async def run():
        r = AsyncHttpClients()
        async def factory():
            return await asyncio.create_task(r.names())
        await r.register("a", factory)
        with pytest.raises(RuntimeError, match="reenter"):
            await asyncio.wait_for(r.client("a"), 1)
        await r.shutdown()
    asyncio.run(run())


def test_shutdown_reentry():
    async def run():
        r = AsyncHttpClients()
        await r.register("a", r.shutdown)
        with pytest.raises(RuntimeError, match="reenter"):
            await asyncio.wait_for(r.client("a"), 1)
        await r.shutdown()
    asyncio.run(run())


def test_failure_recovery():
    async def run():
        r = AsyncHttpClients()
        await r.register("a", lambda: r.names())
        with pytest.raises(RuntimeError):
            await r.client("a")
        await r.replace_factory("a", lambda: AsyncServiceHttp("https://example.com"))
        assert isinstance(await r.client("a"), AsyncServiceHttp)
        await r.shutdown()
    asyncio.run(run())


def test_closed_cached_client():
    async def run():
        r = AsyncHttpClients()
        await r.register("a", lambda: AsyncServiceHttp("https://example.com"))
        service = await r.client("a")
        await service.close()
        with pytest.raises(RuntimeError, match="closed"):
            await r.client("a")
        await r.shutdown()
    asyncio.run(run())
