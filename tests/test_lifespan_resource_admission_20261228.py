import asyncio
import pytest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from pyweb import core_provider_lifespan_resources as m

def test_checked_startup_fails_before_dependent_factory_and_unwinds():
    events=[]
    @asynccontextmanager
    async def first(app):
        events.append("open")
        try:yield "wrong"
        finally:events.append("close")
    def later(app):pytest.fail("must not enter later resource")
    requirements={"first":int}
    lifespan=m.resource_lifespan_checked({"first":first,"later":later},requirements)
    requirements.clear()
    async def run():
        with pytest.raises(TypeError):
            async with lifespan(None):pytest.fail("must not serve")
    asyncio.run(run())
    assert events==["open","close"]

def test_invalid_resource_manager_unwinds_prior_resource():
    events=[]
    @asynccontextmanager
    async def good(app):
        try:yield 1
        finally:events.append("closed")
    async def invalid(app):return 2
    async def run():
        with pytest.raises(TypeError):
            async with m.managed_lifespan(good,invalid)(None):pass
    asyncio.run(run())
    assert events==["closed"]

def test_state_is_readonly_and_cleaned_up():
    app=SimpleNamespace(state=SimpleNamespace())
    @asynccontextmanager
    async def factory(app):yield 1
    async def run():
        async with m.resource_lifespan_state({"db":factory})(app):
            assert app.state.pyweb_resources["db"]==1
            with pytest.raises(TypeError):app.state.pyweb_resources["db"]=2
        assert not hasattr(app.state,"pyweb_resources")
    asyncio.run(run())

def test_dependency_admission():
    f={"a":lambda _:None,"b":lambda _:None}
    for dep in ({"a":"b"},{"a":[[]]},{"a":["b","b"]},{"a":["missing"]}):
        with pytest.raises(ValueError):m.resource_lifespan_dependencies(f,dep)
    with pytest.raises(ValueError):m.resource_selection(f,[[]])

def test_dependency_order_is_deterministic():
    calls=[]
    def factory(name):
        @asynccontextmanager
        async def resource(app):
            calls.append(name)
            yield name
        return resource
    lifespan=m.resource_lifespan_dependencies({k:factory(k) for k in ("a","b","c")},{"a":{"b","c"}})
    async def run():
        async with lifespan(None) as values:assert tuple(values)==("b","c","a")
    asyncio.run(run())
    assert calls==["b","c","a"]
