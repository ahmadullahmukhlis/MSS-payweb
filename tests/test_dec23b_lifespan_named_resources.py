from pyweb.core_provider_lifespan_resources import *
import asyncio
from contextlib import asynccontextmanager
@asynccontextmanager
async def factory(app): yield app
async def read_resources(manager):
    async with manager("app") as values: return values
async def state_test():
    from types import SimpleNamespace
    app=SimpleNamespace(state=SimpleNamespace())
    async with resource_lifespan_state({"db":factory})(app):
        assert app.state.pyweb_resources["db"] is app
    return not hasattr(app.state,"pyweb_resources")

def test_resource_factories():
    assert resource_factories({"db":factory})=={"db":factory}

def test_resource_selection():
    assert resource_selection({"db":factory,"cache":factory},["db"])=={"db":factory}

def test_resource_merge():
    assert set(resource_merge({"db":factory},{"cache":factory}))=={"db","cache"}

def test_named_lifespan():
    assert asyncio.run(read_resources(named_lifespan({"db":factory})))=={"db":"app"}

def test_resource_lifespan_state():
    assert asyncio.run(state_test())

def test_require_resource():
    assert require_resource({"db":1},"db",int)==1

def test_require_resources():
    assert require_resources({"db":1},{"db":int})=={"db":1}

def test_resource_lifespan_checked():
    assert asyncio.run(read_resources(resource_lifespan_checked({"db":factory},{"db":str})))=={"db":"app"}

def test_resource_lifespan_optional():
    assert asyncio.run(read_resources(resource_lifespan_optional({"db":factory},[])))=={}

def test_resource_lifespan_dependencies():
    assert tuple(asyncio.run(read_resources(resource_lifespan_dependencies({"cache":factory,"db":factory},{"cache":["db"]}))))==("db","cache")
