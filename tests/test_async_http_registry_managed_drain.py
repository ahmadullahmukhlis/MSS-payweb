import asyncio
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp
from pyweb.http_client_async_registry import AsyncHttpClients

def test_tracked_borrow():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api") as service:
                assert (await registry.usage())["api"]["active"]==1
                assert service is await registry.client("api")
            assert (await registry.usage())["api"]["active"]==0
    asyncio.run(run())

def test_nested_borrows():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api"):
                async with registry.borrow("api"):
                    assert (await registry.usage())["api"]["active"]==2
                assert (await registry.usage())["api"]["active"]==1
    asyncio.run(run())

def test_close_and_shutdown_refuse_live_use():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api"):
                with pytest.raises(RuntimeError):await registry.close("api")
                with pytest.raises(RuntimeError):await registry.shutdown()
    asyncio.run(run())

def test_exception_releases():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            with pytest.raises(ValueError):
                async with registry.borrow("api"):raise ValueError()
            assert await registry.close("api")
    asyncio.run(run())

def test_cancel_releases():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            entered=asyncio.Event()
            async def job():
                async with registry.borrow("api"):
                    entered.set()
                    await asyncio.Event().wait()
            task=asyncio.create_task(job())
            await entered.wait();task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
            assert await registry.close("api")
    asyncio.run(run())

def test_drain_blocks_new_acquisitions():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api") as service:
                task=asyncio.create_task(registry.close_when_idle("api"))
                await asyncio.sleep(0)
                with pytest.raises(RuntimeError):await registry.client("api")
                with pytest.raises(RuntimeError):await registry.warm(["api"])
                assert not service.client.is_closed
            assert await task and service.client.is_closed
    asyncio.run(run())

def test_drain_timeout_restores_admission():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api"):
                with pytest.raises(TimeoutError):await registry.close_when_idle("api",timeout=.01)
                assert not (await registry.usage())["api"]["draining"]
                assert await registry.client("api")
    asyncio.run(run())

def test_drain_cancel_restores_admission():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            async with registry.borrow("api"):
                task=asyncio.create_task(registry.close_when_idle("api"))
                await asyncio.sleep(0);task.cancel()
                with pytest.raises(asyncio.CancelledError):await task
                assert not (await registry.usage())["api"]["draining"]
    asyncio.run(run())

def test_managed_request_and_stream():
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(200,content=b"ok"))) as raw:
            async with AsyncHttpClients() as registry:
                await registry.register("api",lambda:AsyncServiceHttp("https://example.org",client=raw))
                assert (await registry.request("api","GET","/")).content==b"ok"
                async with registry.stream("api","/") as (_,chunks):
                    assert (await registry.usage())["api"]["active"]==1
                    assert b"".join([c async for c in chunks])==b"ok"
            assert not raw.is_closed
    asyncio.run(run())

def test_unresolved_and_invalid_timeout():
    async def run():
        async with AsyncHttpClients() as registry:
            await registry.register("api",lambda:AsyncServiceHttp("https://example.org"))
            assert not await registry.close_when_idle("api")
            with pytest.raises(ValueError):await registry.close_when_idle("api",timeout=True)
    asyncio.run(run())
