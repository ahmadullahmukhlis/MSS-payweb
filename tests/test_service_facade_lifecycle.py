import asyncio
from contextvars import copy_context
from types import SimpleNamespace
import pytest
from pyweb.container import Container
from pyweb.service_facade import ServiceFacade


def setup():
    container=Container()
    container.instance("mail",SimpleNamespace(send=lambda:"live"))
    return ServiceFacade(container,"mail",methods=["send"])


def fake(name):
    return SimpleNamespace(send=lambda:name)


def test_copy_expires_fail_closed():
    facade=setup()
    with facade.using(fake("test")):
        ctx=copy_context()
        assert ctx.run(facade.call,"send")=="test"
    assert facade.call("send")=="live"
    assert not ctx.run(facade.overridden)
    assert not ctx.run(facade.bound)
    with pytest.raises(RuntimeError,match="expired"):
        ctx.run(facade.call,"send")
    def explicit():
        with facade.without_override():
            assert facade.call("send")=="live"
        with facade.using(fake("fresh")):
            assert facade.call("send")=="fresh"
    ctx.run(explicit)


def test_nested_exception_restores_outer():
    facade=setup()
    with facade.using(fake("outer")):
        with pytest.raises(ValueError):
            with facade.using(fake("inner")):
                ctx=copy_context()
                raise ValueError()
        assert facade.call("send")=="outer"
        with pytest.raises(RuntimeError):
            ctx.run(facade.call,"send")
    assert facade.call("send")=="live"


def test_detached_async_task():
    async def run():
        facade=setup()
        gate=asyncio.Event()
        async def task():
            await gate.wait()
            with pytest.raises(RuntimeError):
                await facade.call_async("send")
        with facade.using(fake("test")):
            pending=asyncio.create_task(task())
        gate.set()
        await asyncio.wait_for(pending,timeout=2)
    asyncio.run(run())


def test_concurrent_overrides():
    async def run():
        facade=setup()
        barrier=asyncio.Barrier(2)
        async def worker(name):
            with facade.using(fake(name)):
                await barrier.wait()
                return await facade.call_async("send")
        assert await asyncio.gather(worker("a"),worker("b"))==["a","b"]
    asyncio.run(run())
