import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.health_async_registry import AsyncHealthChecks
from pyweb.health_cached_report import CachedHealthReport

def setup():
    clock=[0];calls=[];state=[True]
    async def probe():calls.append(1);await asyncio.sleep(0);return state[0]
    checks=AsyncHealthChecks().register("db",probe)
    return CachedHealthReport(checks,clock=lambda:clock[0]),clock,calls,state,checks

def test_single_flight():
    async def main():
        s,_,calls,_,_=setup()
        assert all(await asyncio.gather(*(s.ready() for _ in range(10))))
        assert len(calls)==1
    asyncio.run(main())

def test_expiry():
    async def main():
        s,c,calls,_,_=setup();await s.ready();c[0]=5;await s.ready()
        assert len(calls)==2
    asyncio.run(main())

def test_failure_ttl():
    async def main():
        s,c,calls,state,_=setup();state[0]=False
        assert not await s.ready()
        c[0]=1;state[0]=True
        assert await s.ready() and len(calls)==2
    asyncio.run(main())

def test_invalidate():
    async def main():
        s,_,calls,_,_=setup();await s.ready();await s.invalidate()
        assert not (await s.freshness())["fresh"]
        await s.ready();assert len(calls)==2
    asyncio.run(main())

def test_force():
    async def main():
        s,_,calls,_,_=setup();await s.report();await s.report(force=True)
        assert len(calls)==2
    asyncio.run(main())

def test_copy():
    async def main():
        s,_,_,_,_=setup();r=await s.report();r["checks"]["db"]["ok"]=False
        assert (await s.report())["checks"]["db"]["ok"]
    asyncio.run(main())

def test_pinned_registry():
    async def main():
        s,_,_,_,checks=setup();checks.remove("db")
        assert (await s.report())["checks"]["db"]["ok"]
    asyncio.run(main())

def test_clock():
    async def main():
        s,c,_,_,_=setup();await s.ready();c[0]=-1
        with pytest.raises(ValueError):await s.ready()
    asyncio.run(main())

def test_public_report():
    s,_,_,_,_=setup();app=FastAPI();app.include_router(s.router())
    with TestClient(app) as c:
        response=c.get("/health/ready")
        assert response.json()=={"status":"ok"}
        assert response.headers["cache-control"]=="no-store"

def test_private_details():
    s,_,_,_,_=setup();app=FastAPI();app.include_router(s.router(current_user=lambda:"a",authorize=lambda a:False))
    with TestClient(app) as c:assert c.get("/health/details").status_code==403
