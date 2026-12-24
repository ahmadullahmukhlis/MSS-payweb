import asyncio
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp
from pyweb.http_client_async_registry import AsyncHttpClients

def test_single_creation_and_catalog():
    async def run():
        registry=AsyncHttpClients()
        calls=[]
        async def factory():
            calls.append(True)
            await asyncio.sleep(0)
            return AsyncServiceHttp("https://example.test")
        async with registry:
            await registry.register("api",factory)
            assert await registry.has("api")
            assert not await registry.resolved("api")
            first,second=await asyncio.gather(registry.client("api"),registry.client("api"))
            assert first is second and calls==[True]
            assert await registry.catalog()=={"api":{"resolved":True}}
            assert await registry.names()==("api",)
        assert first.client.is_closed
        with pytest.raises(RuntimeError):await registry.client("api")
    asyncio.run(run())

def test_warm_preflight_and_borrowed_ownership():
    async def run():
        calls=[]
        async with httpx.AsyncClient() as client:
            async with AsyncHttpClients() as registry:
                def factory():
                    calls.append(True)
                    return AsyncServiceHttp("https://example.test",client=client)
                await registry.register_many({"api":factory,"other":factory})
                with pytest.raises(KeyError):await registry.warm(["api","missing"])
                assert not calls
                values=await registry.warm(["other","api"])
                assert list(values)==["other","api"]
                assert await registry.close("api")
                assert not await registry.close("api")
                assert not client.is_closed
            assert not client.is_closed
    asyncio.run(run())

def test_invalid_factory_and_duplicate_are_not_registered():
    async def run():
        async with AsyncHttpClients() as registry:
            with pytest.raises(TypeError):await registry.register_many({"api":lambda:None,"bad":3})
            assert await registry.names()==()
            await registry.register("api",lambda:None)
            with pytest.raises(ValueError):await registry.register_many({"api":lambda:None,"other":lambda:None})
            assert await registry.names()==("api",)
            with pytest.raises(TypeError):await registry.client("api")
            assert not await registry.resolved("api")
    asyncio.run(run())
