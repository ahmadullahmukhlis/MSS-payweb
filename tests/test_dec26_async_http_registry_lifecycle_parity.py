import asyncio

import pytest

from pyweb.http_client_async import AsyncServiceHttp
from pyweb.http_client_async_registry import AsyncHttpClients


def run(scenario):
    asyncio.run(scenario())


def factory():
    return AsyncServiceHttp("https://example.com")


def test_register_if_missing():
    async def scenario():
        async with AsyncHttpClients() as registry:
            assert await registry.register_if_missing("a", factory)
            assert not await registry.register_if_missing("a", factory)
    run(scenario)


def test_resolution_inventory():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            await registry.client("a")
            assert await registry.resolved_names() == ("a",)
            assert await registry.unresolved_names() == ("b",)
    run(scenario)


def test_require_names():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register("a", factory)
            assert await registry.require_names(["a"]) == ("a",)
            with pytest.raises(KeyError):
                await registry.require_names(["missing"])
    run(scenario)


def test_warm_all():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            assert set(await registry.warm_all()) == {"a", "b"}
    run(scenario)


def test_warm_unresolved():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            await registry.client("a")
            assert set(await registry.warm_unresolved()) == {"b"}
    run(scenario)


def test_close_many():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            client = await registry.client("a")
            assert await registry.close_many(["a", "b"]) == {"a": True, "b": False}
            assert client.client.is_closed
            assert await registry.names() == ("a", "b")
    run(scenario)


def test_unregister_many():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            client = await registry.client("a")
            assert await registry.unregister_many(["a", "b"]) == ("a", "b")
            assert client.client.is_closed
            assert await registry.names() == ()
    run(scenario)


def test_replace_factory():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register("a", factory)
            first = await registry.client("a")
            await registry.replace_factory("a", lambda: AsyncServiceHttp("https://example.org"))
            assert first.client.is_closed
            assert (await registry.client("a")).base == "https://example.org"
    run(scenario)


def test_restart():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register("a", factory)
            first = await registry.client("a")
            second = await registry.restart("a")
            assert first is not second and first.client.is_closed
    run(scenario)


def test_busy_preflight():
    async def scenario():
        async with AsyncHttpClients() as registry:
            await registry.register_many({"a": factory, "b": factory})
            first = await registry.client("a")
            async with registry.borrow("b"):
                with pytest.raises(RuntimeError):
                    await registry.close_many(["a", "b"])
                with pytest.raises(RuntimeError):
                    await registry.replace_factory("b", factory)
            assert not first.client.is_closed
    run(scenario)
