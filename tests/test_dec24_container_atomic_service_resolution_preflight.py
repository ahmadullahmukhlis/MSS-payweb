import asyncio
from types import SimpleNamespace
import pytest
from pyweb.container import Container
from pyweb.container_service_dependency import resolve_services,resolve_service_contracts,resolve_async_contracts,resolve_checked_lifetime,resolve_authorized_contracts,service_keys

def request(c):return SimpleNamespace(app=SimpleNamespace(container=c))

def test_preflight_missing_does_not_resolve_earlier_factory():
    c=Container()
    seen=[]
    c.bind("a",lambda _:seen.append(1) or 1)
    with pytest.raises(KeyError):resolve_services(["a","missing"])(request(c))
    with pytest.raises(LookupError):resolve_service_contracts({"a":int,"missing":str})(request(c))
    assert seen==[]

def test_async_preflight_and_types():
    async def run():
        c=Container()
        seen=[]
        c.bind("a",lambda _:seen.append(1) or 1)
        with pytest.raises(LookupError):
            await resolve_async_contracts({"a":int,"missing":str})(request(c))
        assert seen==[]
        assert await resolve_async_contracts({"a":int})(request(c))=={"a":1}
        with pytest.raises(TypeError):await resolve_async_contracts({"a":str})(request(c))
    asyncio.run(run())

def test_instance_lifetime_and_invalid_configuration():
    c=Container()
    c.instance("value",7)
    assert resolve_checked_lifetime("value","instance")(request(c))==7
    with pytest.raises(RuntimeError):resolve_checked_lifetime("value","scoped")(request(c))
    with pytest.raises(ValueError):service_keys([[]])
    with pytest.raises(TypeError):resolve_authorized_contracts({"value":int},None)
