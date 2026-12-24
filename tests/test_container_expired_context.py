import asyncio
from contextvars import copy_context
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.container import Container, ScopeMiddleware


def setup():
    c=Container()
    c.scoped("service",lambda _:object())
    c.singleton("global",lambda _:object())
    return c


def check_expired(c):
    assert not c.in_scope()
    assert not c.resolved("service")
    assert not c.forget_scoped("service")
    assert c.resolution_status(["service"])["service"]["resolved"] is False
    for operation in (lambda:c.resolve("service"),c.scope_keys,c.clear_scope,c.scope_count):
        with pytest.raises(RuntimeError,match="scope"):
            operation()


def test_copied_context_expires_and_can_open_fresh_scope():
    c=setup()
    with c.scope():
        first=c.resolve("service")
        global_service=c.resolve("global")
        context=copy_context()
        assert context.run(c.resolve,"service") is first
    context.run(check_expired,c)
    def fresh():
        with c.scope():
            assert c.resolve("service") is not first
            assert c.resolve("global") is global_service
        check_expired(c)
    context.run(fresh)


def test_nested_scope_restores_parent_and_clears_only_child():
    c=setup()
    with c.scope():
        parent=c.resolve("service")
        with c.scope():
            assert c.resolve("service") is not parent
            child=copy_context()
        assert c.resolve("service") is parent
        child.run(check_expired,c)
    check_expired(c)


def test_exception_exit_invalidation():
    c=setup()
    with pytest.raises(ValueError):
        with c.scope():
            c.resolve("service")
            context=copy_context()
            raise ValueError("request failed")
    context.run(check_expired,c)


def test_thread_context_copy_cannot_reuse_expired_service():
    c=setup()
    with c.scope():
        first=c.resolve("service")
        context=copy_context()
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(context.run,check_expired,c).result(timeout=3)


@pytest.mark.parametrize("kind",["http","websocket"])
def test_detached_task_after_middleware(kind):
    async def run():
        c=setup()
        gate=asyncio.Event()
        pending=[]
        async def app(scope,receive,send):
            first=c.resolve("service")
            async def detached():
                await gate.wait()
                check_expired(c)
                with c.scope():
                    assert c.resolve("service") is not first
            pending.append(asyncio.create_task(detached()))
        middleware=ScopeMiddleware(app,container=c)
        await middleware({"type":kind},None,None)
        gate.set()
        await asyncio.wait_for(pending[0],timeout=3)
    asyncio.run(run())


def test_independent_concurrent_scopes():
    async def run():
        c=setup()
        barrier=asyncio.Barrier(2)
        async def request():
            with c.scope():
                value=c.resolve("service")
                await barrier.wait()
                assert c.resolve("service") is value
                return value
        first,second=await asyncio.gather(request(),request())
        assert first is not second
    asyncio.run(run())
