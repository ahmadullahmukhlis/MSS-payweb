import asyncio
from types import SimpleNamespace as N

import pytest
from fastapi import HTTPException
from pyweb.container import Container
import pyweb.container_service_dependency as m


@pytest.fixture
def request_context():
    container = Container()
    container.instance("a", 1)
    return N(app=N(container=container))


def test_value():
    assert asyncio.run(m.async_service_value(1)) == 1


def test_permission():
    with pytest.raises(HTTPException):
        asyncio.run(m.async_service_permission(None, "a", lambda *_: False))


def test_resolve(request_context):
    assert asyncio.run(m.resolve_async_service("a", expected_type=int)(request_context)) == 1


def test_contracts(request_context):
    assert asyncio.run(m.resolve_async_contracts({"a": int})(request_context)) == {"a": 1}


def test_auth(request_context):
    assert asyncio.run(m.resolve_async_authorized("a", lambda *_: True)(request_context)) == 1


def test_auth_contract(request_context):
    assert asyncio.run(m.resolve_async_authorized_contracts({"a": int}, lambda *_: True)(request_context)) == {"a": 1}


def test_pipeline(request_context):
    assert asyncio.run(m.resolve_async_pipeline("a", [lambda x: x + 1])(request_context)) == 2


def test_timeout(request_context):
    assert asyncio.run(m.resolve_async_timeout("a", 1)(request_context)) == 1


def test_scope():
    container = Container()
    container.scoped("a", lambda _: 1)
    request = N(app=N(container=container))

    async def run():
        values = []
        async for value in m.resolve_async_scope({"a": int})(request):
            assert container.in_scope()
            values.append(value)
        assert not container.in_scope()
        return values

    assert asyncio.run(run()) == [{"a": 1}]


def test_factory(request_context):
    assert asyncio.run(m.resolve_async_factory("a", str)(request_context)) == "1"
