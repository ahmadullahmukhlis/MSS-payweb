import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from pyweb.provider_resource_graph import resource_spec
from pyweb.provider_resource_readiness import ResourceCheck, ResourceReadiness


@asynccontextmanager
async def factory(app, deps):
    yield 1


def specs():
    return {"db": resource_spec(factory, kind=int),
            "service": resource_spec(factory, depends=("db",))}


def app(values):
    return SimpleNamespace(state=SimpleNamespace(pyweb_resource_graph=values))


def run(values, checks=None):
    return asyncio.run(ResourceReadiness(specs(), checks or {}).report(app(values)))


def test_healthy_graph():
    assert run({"db": 1, "service": 2})["ready"]


def test_missing_resource():
    result = run({"service": 2})
    assert not result["ready"]
    assert result["resources"]["db"]["status"] == "missing"
    assert result["resources"]["service"]["status"] == "dependency_unavailable"


def test_kind_validation():
    assert run({"db": "invalid", "service": 2})["resources"]["db"]["status"] == "invalid"


def test_async_check():
    async def check(value):
        return value == 1
    assert run({"db": 1, "service": 2}, {"db": ResourceCheck(check)})["ready"]


def test_strict_boolean_and_dependency():
    result = run({"db": 1, "service": 2}, {"db": ResourceCheck(lambda v: 1),
        "service": ResourceCheck(lambda v: pytest.fail("dependency must be ready"))})
    assert result["resources"]["db"]["status"] == "unready"
    assert result["resources"]["service"]["status"] == "dependency_unavailable"


def test_timeout():
    async def check(value):
        await asyncio.sleep(1)
        return True
    assert run({"db": 1, "service": 2}, {"db": ResourceCheck(check, timeout=.01)})["resources"]["db"]["status"] == "timeout"


def test_exception_redacted():
    def check(value):
        raise RuntimeError("private data")
    result = run({"db": 1, "service": 2}, {"db": ResourceCheck(check)})
    assert result["resources"]["db"]["status"] == "error"
    assert "private data" not in str(result)


def test_optional_leaf():
    result = run({"db": 1, "service": 2},
                 {"service": ResourceCheck(lambda value: False, critical=False)})
    assert result["ready"]


def test_private_response_and_requirement():
    async def execute():
        readiness = ResourceReadiness(specs(), {})
        response = await readiness.response(app({}))
        assert response.status_code == 503 and response.body == b'{"ready":false}'
        assert response.headers["cache-control"] == "no-store"
        with pytest.raises(RuntimeError):
            await readiness.require(app({}))
    asyncio.run(execute())


def test_configuration_validation():
    with pytest.raises(ValueError):
        ResourceCheck(lambda value: True, timeout=0)
    with pytest.raises(ValueError):
        ResourceReadiness(specs(), {"unknown": ResourceCheck(lambda value: True)})
