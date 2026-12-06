import asyncio
import pytest
from fastapi.testclient import TestClient
from pyweb import Application, Container, Router


class Dependency:
    pass


class Consumer:
    def __init__(self, dependency: Dependency, label='default'):
        self.dependency = dependency
        self.label = label


def test_lifetimes_and_autowiring():
    c = Container()
    c.autowire(Dependency, scoped=True)
    c.autowire(Consumer)
    with pytest.raises(RuntimeError, match='active scope'):
        c.resolve(Dependency)
    with c.scope():
        first = c.resolve(Consumer)
        assert first.label == 'default'
        assert c.resolve(Consumer) is not first
        assert c.resolve(Consumer).dependency is first.dependency
        with c.scope():
            assert c.resolve(Dependency) is not first.dependency
        assert c.resolve(Dependency) is first.dependency
    with c.scope():
        assert c.resolve(Dependency) is not first.dependency
    c.bind('single', lambda _: object(), singleton=True)
    assert c.resolve('single') is c.resolve('single')


def test_cycle_and_captive_dependency():
    c = Container()
    c.bind('a', lambda c: c.resolve('b'))
    c.bind('b', lambda c: c.resolve('a'))
    with pytest.raises(RuntimeError, match='Circular'):
        c.resolve('a')
    c.bind('s', lambda _: object(), scoped=True)
    c.bind('middle', lambda c: c.resolve('s'))
    c.bind('single', lambda c: c.resolve('middle'), singleton=True)
    with c.scope(), pytest.raises(RuntimeError, match='Singleton cannot'):
        c.resolve('single')
    c.bind('a', lambda _: 1)
    assert c.resolve('a') == 1


def test_concurrent_scopes():
    c = Container()
    c.bind('x', lambda _: object(), scoped=True)
    async def worker():
        with c.scope():
            value = c.resolve('x')
            await asyncio.sleep(0)
            assert c.resolve('x') is value
            return value
    async def run():
        a, b = await asyncio.gather(worker(), worker())
        assert a is not b
    asyncio.run(run())


def test_http_scope():
    router = Router()
    app = Application(router)
    app.container.bind('request', lambda _: object(), scoped=True)
    seen = []
    @app.get('/scope-check')
    def check():
        value = app.container.resolve('request')
        assert value is app.container.resolve('request')
        seen.append(value)
        return {'ok': True}
    with TestClient(app) as client:
        assert client.get('/scope-check').json() == {'ok': True}
        assert client.get('/scope-check').status_code == 200
    assert seen[0] is not seen[1]
