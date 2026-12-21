import pytest
from types import SimpleNamespace as N
from pyweb.container_service_dependency import *
class Fake:
    def bound(self,k):return k=="a"
    def resolve(self,k):return 1
    def lifetime(self,k):return "scoped"
def patch(monkeypatch):
    import pyweb.container_service_dependency as m
    monkeypatch.setattr(m,"request_container",lambda _:Fake())
    monkeypatch.setattr(m,"resolve_service",lambda key:lambda _:1)
def test_contracts():
    with pytest.raises(TypeError):service_contracts({"a":1})
def test_require():
    with pytest.raises(LookupError):require_service_contracts(Fake(),{"b":int})
def test_resolve(monkeypatch):
    patch(monkeypatch);assert resolve_service_contracts({"a":int})(None)=={"a":1}
def test_permission():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):service_permission(None,"a",lambda *_:False)
def test_authorized(monkeypatch):
    patch(monkeypatch);assert resolve_authorized_service("a",lambda *_:True)(None)==1
def test_auth_contracts(monkeypatch):
    patch(monkeypatch);assert resolve_authorized_contracts({"a":int},lambda *_:True)(None)=={"a":1}
def test_lifetime(monkeypatch):
    patch(monkeypatch);assert resolve_checked_lifetime("a","scoped")(None)==1
def test_pipeline(monkeypatch):
    patch(monkeypatch);assert resolve_service_pipeline("a",[lambda x:x+1])(None)==2
def test_report():assert service_contract_report(Fake(),{"a":int,"b":int})["missing"]==("b",)
def test_scope(monkeypatch):
    import asyncio
    from contextlib import nullcontext
    patch(monkeypatch);monkeypatch.setattr(Fake,"scope",lambda self:nullcontext(),raising=False)
    async def run():
        async for v in resolve_service_scope({"a":int})(None):assert v=={"a":1}
    asyncio.run(run())
