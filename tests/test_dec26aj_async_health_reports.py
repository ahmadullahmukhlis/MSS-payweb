import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.health_async_registry import AsyncHealthChecks

async def ok():return True
async def fail():return False
def setup():return AsyncHealthChecks().register("db",ok).register("mail",fail,critical=False)
def run(c):return asyncio.run(c)

def test_async_policy():
    async def allow(a,n):return a=="operator"
    result=run(setup().authorized_report(["db","mail"],actor="operator",authorize=allow))
    assert result["ready"] and result["passed"]==1 and result["failed"]==("mail",)

def test_all_authorized_before_probes():
    async def unexpected():pytest.fail("probe before authorization")
    h=AsyncHealthChecks().register("db",unexpected).register("mail",ok)
    with pytest.raises(PermissionError):run(h.authorized_report(["db","mail"],actor="a",authorize=lambda a,n:n=="db"))

def test_configuration_snapshot():
    h=setup()
    async def allow(a,n):
        h.replace("db",fail)
        return True
    assert run(h.authorized_report(["db"],actor="a",authorize=allow))["ready"]
    assert not run(h.ready())

def test_policy_deadline():
    async def slow(*args):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return True
    with pytest.raises(TimeoutError):run(setup().authorized_report(["db"],actor="a",authorize=slow,authorization_timeout=.01))

def test_probe_deadline():
    async def slow():await asyncio.sleep(10)
    h=AsyncHealthChecks().register("db",slow)
    assert not run(h.authorized_report(["db"],actor="a",authorize=lambda *a:True,deadline=.01))["ready"]

def test_configure_atomic():
    h=setup();old=h.catalog()
    with pytest.raises(ValueError):h.configure_many({"db":{"critical":False,"timeout":1},"mail":{"critical":True,"timeout":0}})
    assert h.catalog()==old
    h.configure_many({"mail":{"critical":True,"timeout":1}})
    assert not run(h.ready())

def test_clone():
    h=setup();c=h.clone();c.remove("db")
    assert h.names()==("db","mail") and c.names()==("mail",)

def test_empty():
    with pytest.raises(ValueError):run(setup().authorized_report([],actor="a",authorize=lambda *a:True))

def test_http_report():
    h=setup();app=FastAPI();app.include_router(h.protected_router(lambda:"a",lambda a,n:n=="db"))
    with TestClient(app) as c:
        r=c.get("/health/report",params={"name":"db"})
        assert r.status_code==200 and r.headers["cache-control"]=="private, no-store"
        assert c.get("/health/report",params={"name":"mail"}).status_code==403
        assert c.get("/health/report",params={"name":"unknown"}).status_code==422

def test_http_critical():
    h=setup();h.replace("db",fail)
    app=FastAPI();app.include_router(h.protected_router(lambda:"a",lambda *a:True))
    with TestClient(app) as c:
        assert c.get("/health/report",params={"name":"db"}).status_code==503
