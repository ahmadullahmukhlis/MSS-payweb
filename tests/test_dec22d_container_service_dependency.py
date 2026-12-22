import asyncio,pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
import pyweb.container_service_dependency as m
@pytest.fixture(autouse=True)
def adapters(monkeypatch):
    monkeypatch.setattr(m,"resolve_service",lambda k:lambda r:1)
    monkeypatch.setattr(m,"request_container",lambda r:N(bound=lambda k:True,scope=lambda:nullcontext()))
def test_value():assert asyncio.run(m.async_service_value(1))==1
def test_permission():
    with pytest.raises(Exception):asyncio.run(m.async_service_permission(None,"a",lambda *_:False))
def test_resolve():assert asyncio.run(m.resolve_async_service("a",expected_type=int)(None))==1
def test_contracts():assert asyncio.run(m.resolve_async_contracts({"a":int})(None))=={"a":1}
def test_auth():assert asyncio.run(m.resolve_async_authorized("a",lambda *_:True)(None))==1
def test_auth_contract():assert asyncio.run(m.resolve_async_authorized_contracts({"a":int},lambda *_:True)(None))=={"a":1}
def test_pipeline():assert asyncio.run(m.resolve_async_pipeline("a",[lambda x:x+1])(None))==2
def test_timeout():assert asyncio.run(m.resolve_async_timeout("a",1)(None))==1
def test_scope():
    async def run():
        async for v in m.resolve_async_scope({"a":int})(None):return v
    assert asyncio.run(run())=={"a":1}
def test_factory():assert asyncio.run(m.resolve_async_factory("a",str)(None))=="1"
