import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.distributed_rate_limit_route_contract import (
    limit_dependency,strict_limit_dependency,multi_limit_dependency,compose_identities,rate_decision,
)


class Limiter:
    def __init__(self,result=True):
        self.result=result
        self.keys=[]
    async def allow(self,key):
        self.keys.append(key)
        if isinstance(self.result,Exception):raise self.result
        return self.result


def client(dependency):
    app=FastAPI()
    @app.get("/",dependencies=[Depends(dependency)])
    def endpoint():
        return {"ok":True}
    return TestClient(app)


def test_legacy_async_backend_and_raw_key():
    l=Limiter()
    async def identity(request):return "user"
    c=client(limit_dependency(l,identity,namespace="api"))
    assert c.get("/").status_code==200
    assert l.keys==["api:user"]


def test_strict_async_denial():
    l=Limiter(False)
    c=client(strict_limit_dependency(l,lambda r:"user",namespace="api"))
    assert c.get("/").status_code==429
    assert l.keys[0].startswith("api:") and "user" not in l.keys[0]


def test_legacy_nonboolean_denied():
    c=client(limit_dependency(Limiter(1),lambda r:"user",namespace="api"))
    assert c.get("/").status_code==503


def test_private_backend_failure():
    c=client(strict_limit_dependency(Limiter(RuntimeError("secret details")),lambda r:"user",namespace="api"))
    result=c.get("/")
    assert result.status_code==503
    assert result.headers["cache-control"]=="no-store"
    assert "secret details" not in result.text


def test_invalid_identity_before_permit():
    l=Limiter()
    c=client(strict_limit_dependency(l,lambda r:"",namespace="api"))
    assert c.get("/").status_code==400 and not l.keys


def test_multi_preflight():
    a,b=Limiter(),Limiter()
    c=client(multi_limit_dependency([(a,lambda r:"user","a"),(b,lambda r:"","b")]))
    assert c.get("/").status_code==400
    assert not a.keys and not b.keys


def test_multi_stops_on_denial():
    a,b=Limiter(False),Limiter()
    c=client(multi_limit_dependency([(a,lambda r:"user","a"),(b,lambda r:"user","b")]))
    assert c.get("/").status_code==429 and not b.keys


def test_async_composed_identity():
    l=Limiter()
    async def identity(r):return "user"
    c=client(strict_limit_dependency(l,compose_identities(identity,lambda r:"tenant"),namespace="api"))
    assert c.get("/").status_code==200 and len(l.keys)==1


def test_configuration_validation():
    with pytest.raises(TypeError):strict_limit_dependency(object(),lambda r:"user",namespace="api")
    with pytest.raises(ValueError):limit_dependency(Limiter(),lambda r:"user",namespace="bad:name")


def test_sync_decision_rejects_coroutine():
    with pytest.raises(TypeError):rate_decision(Limiter(),"api","user")
