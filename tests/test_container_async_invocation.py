import asyncio

import pytest

from pyweb.container import Container


class Service:
    pass


def test_async_call_injects_and_awaits():
    container = Container()
    service = Service()
    container.instance(Service, service)

    async def callback(dep: Service, value=1):
        await asyncio.sleep(0)
        return dep, value

    assert asyncio.run(container.call_async(callback, arguments={"value": 2})) == (service, 2)
    assert asyncio.run(container.call_async(lambda: 3)) == 3


def test_async_scope_survives_await_and_cleans_up():
    container = Container()
    container.scoped(Service, lambda _: Service())

    async def callback(dep: Service):
        await asyncio.sleep(0)
        assert container.resolve(Service) is dep
        return dep

    first = asyncio.run(container.call_async_in_scope(callback))
    second = asyncio.run(container.call_async_in_scope(callback))
    assert first is not second
    assert not container.in_scope()

    async def failing(dep: Service):
        raise RuntimeError("failure")

    with pytest.raises(RuntimeError, match="failure"):
        asyncio.run(container.call_async_in_scope(failing))
    assert not container.in_scope()


def test_async_call_validates_arguments_and_preserves_sync_contract():
    container = Container()

    async def callback(value=1):
        return value

    with pytest.raises(ValueError, match="Unexpected arguments"):
        asyncio.run(container.call_async(callback, arguments={"unknown": 1}))
    with pytest.raises(TypeError, match="synchronous"):
        container.call(callback)
