import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.health_async_registry import AsyncHealthChecks
from pyweb.health_cached_report import CachedHealthReport

def setup():
    clock=[100];calls=[]
    async def probe():calls.append(1);return True
    registry=AsyncHealthChecks().register("db",probe)
    return CachedHealthReport(registry,clock=lambda:clock[0]),clock,calls
def run(fn):asyncio.run(fn())
def test_registry_copy():
    async def main():
        s,c,calls=setup();s.checks.remove("db")
        assert s.names()==("db",) and await s.ready()
        assert len(calls)==1
    run(main)
def test_catalog_copy():
    s,_,_=setup();s.catalog()["db"]["critical"]=False
    assert s.catalog()["db"]["critical"]
def test_initial_metadata():
    async def main():
        s,_,_=setup();r=await s.snapshot_status()
        assert r["generation"]==0 and r["age"] is None and not r["fresh"]
    run(main)
def test_age():
    async def main():
        s,c,_=setup();await s.report();c[0]+=2
        r=await s.snapshot_status()
        assert r["age"]==2 and r["remaining"]==3 and r["generation"]==1
    run(main)
def test_hits_generation():
    async def main():
        s,_,_=setup();await s.report();await s.report();await s.report(force=True)
        r=await s.snapshot_status()
        assert (r["hits"],r["refreshes"],r["generation"])==(1,2,2)
    run(main)
def test_invalidate():
    async def main():
        s,_,_=setup();await s.report();await s.invalidate()
        r=await s.snapshot_status()
        assert r["invalidations"]==1 and not r["fresh"] and r["age"] is None
    run(main)
def test_summary():
    async def main():
        async def yes():return True
        async def no():return False
        s=CachedHealthReport(AsyncHealthChecks().register("db",yes).register("optional",no,critical=False))
        assert await s.summary()=={"ready":True,"total":2,"passed":1,"failed":("optional",),"critical_failed":()}
    run(main)
def test_admin_disabled():
    s,_,_=setup();app=FastAPI();app.include_router(s.router())
    with TestClient(app) as c:assert c.post("/health/refresh").status_code==404
def test_admin_policy():
    s,_,calls=setup();app=FastAPI()
    app.include_router(s.router(current_user=lambda:"operator",authorize=lambda a:True,authorize_admin=lambda a,action:action=="status"))
    with TestClient(app) as c:
        assert c.get("/health/cache-status").status_code==200
        assert c.post("/health/refresh").status_code==403
        assert c.post("/health/invalidate").status_code==403
        assert not calls
def test_admin_refresh():
    s,_,calls=setup();app=FastAPI()
    app.include_router(s.router(current_user=lambda:"operator",authorize=lambda a:True,authorize_admin=lambda *a:True))
    with TestClient(app) as c:
        assert c.get("/health/ready").status_code==200
        assert c.post("/health/refresh").status_code==200
        assert c.post("/health/invalidate").status_code==200
        r=c.get("/health/cache-status")
        assert r.json()["generation"]==2 and not r.json()["fresh"]
        assert r.headers["cache-control"]=="no-store" and len(calls)==2
