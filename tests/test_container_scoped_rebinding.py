import asyncio

from pyweb.container import Container


def test_rebinding_scoped_service_invalidates_existing_scope_cache():
    container = Container()
    container.bind('service', lambda _: object(), scoped=True)
    with container.scope():
        original = container.resolve('service')
        container.bind('service', lambda _: object(), scoped=True)
        replacement = container.resolve('service')
        assert replacement is not original
        assert container.resolve('service') is replacement


def test_nested_scope_rebinding_invalidates_outer_cached_binding():
    container = Container()
    container.bind('service', lambda _: object(), scoped=True)
    with container.scope():
        outer = container.resolve('service')
        with container.scope():
            container.bind('service', lambda _: object(), scoped=True)
            inner = container.resolve('service')
        replacement = container.resolve('service')
        assert replacement is not outer
        assert replacement is not inner
        assert container.resolve('service') is replacement


def test_concurrent_scope_rebinding_invalidates_each_scope():
    container = Container()
    container.bind('service', lambda _: object(), scoped=True)
    async def scenario():
        ready = asyncio.Event()
        changed = asyncio.Event()
        async def reader():
            with container.scope():
                old = container.resolve('service')
                ready.set()
                await changed.wait()
                new = container.resolve('service')
                assert old is not new
                assert container.resolve('service') is new
                return new
        async def writer():
            await ready.wait()
            with container.scope():
                container.bind('service', lambda _: object(), scoped=True)
                value = container.resolve('service')
                changed.set()
                return value
        first, second = await asyncio.gather(reader(), writer())
        assert first is not second
    asyncio.run(scenario())


def test_same_factory_re_registration_refreshes_scoped_value():
    container = Container()
    def factory(_):
        return object()
    container.bind('service', factory, scoped=True)
    with container.scope():
        before = container.resolve('service')
        container.bind('service', factory, scoped=True)
        assert container.resolve('service') is not before
