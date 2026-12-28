import asyncio
from types import SimpleNamespace as N

import pytest
from fastapi import HTTPException
from pyweb.container import Container
from pyweb.container_service_dependency import *


def make_container():
    container = Container()
    container.scoped("a", lambda _: 1)
    return container


@pytest.fixture
def request_context():
    container = make_container()
    with container.scope():
        yield N(app=N(container=container))


def test_contracts():
    with pytest.raises(TypeError):
        service_contracts({"a": 1})


def test_require():
    with pytest.raises(LookupError):
        require_service_contracts(make_container(), {"b": int})


def test_resolve(request_context):
    assert resolve_service_contracts({"a": int})(request_context) == {"a": 1}


def test_permission():
    with pytest.raises(HTTPException):
        service_permission(None, "a", lambda *_: False)


def test_authorized(request_context):
    assert resolve_authorized_service("a", lambda *_: True)(request_context) == 1


def test_auth_contracts(request_context):
    assert resolve_authorized_contracts({"a": int}, lambda *_: True)(request_context) == {"a": 1}


def test_lifetime(request_context):
    assert resolve_checked_lifetime("a", "scoped")(request_context) == 1


def test_pipeline(request_context):
    assert resolve_service_pipeline("a", [lambda x: x + 1])(request_context) == 2


def test_report():
    assert service_contract_report(make_container(), {"a": int, "b": int})["missing"] == ("b",)


def test_scope():
    container = make_container()
    request = N(app=N(container=container))

    async def run():
        values = []
        async for value in resolve_service_scope({"a": int})(request):
            assert container.in_scope()
            values.append(value)
        assert not container.in_scope()
        return values

    assert asyncio.run(run()) == [{"a": 1}]
