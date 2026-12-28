import asyncio
import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb.rate_limit_async_token_bucket import AsyncTokenBucket
from pyweb.rate_limit_reported_policies import ReportedRateLimits

def setup(**options):
    b=AsyncTokenBucket(3,1,clock=lambda:0,**options)
    r=ReportedRateLimits(retry_after=7)
    for n in ("user","api"):r.register(n,b,lambda req:"private-user")
    return r,b

def run(coro):return asyncio.run(coro)

def test_report():
    async def main():
        r,b=setup()
        row=await r.admission_report({"user":"private","api":"private"},costs={"user":2,"api":3})
        assert row=={"allowed":True,"reason":"allowed","blocked":(),"remaining":{"user":1,"api":0},"retry_after":0}
        assert "private" not in str(row)
    run(main())
def test_atomic_denial():
    async def main():
        r,b=setup();await r.admission_report({"user":"u"},costs={"user":3})
        row=await r.admission_report({"user":"u","api":"u"},costs={"user":2,"api":1})
        assert row["blocked"]==("user",) and row["remaining"]["api"]==3
        assert row["retry_after"]==2
    run(main())
def test_dynamic_retry():
    async def main():
        r,b=setup();await r.admission_report({"user":"u"},costs={"user":3})
        with pytest.raises(HTTPException) as e:await r.require_report({"user":"u"},costs={"user":2})
        assert e.value.status_code==429 and e.value.headers["Retry-After"]=="2"
    run(main())
def test_capacity():
    async def main():
        r,b=setup(maximum_keys=1);await r.admission_report({"user":"u"})
        with pytest.raises(HTTPException) as e:await r.require_report({"api":"u"})
        assert e.value.status_code==503 and e.value.headers["Retry-After"]=="7"
    run(main())
def test_inspect():
    async def main():
        r,b=setup()
        assert (await r.inspect_report({"user":"u"}))["user"]["remaining"]==3
        assert (await b.statistics())["active"]==0
    run(main())
def test_cost_preflight():
    async def main():
        r,b=setup()
        with pytest.raises(ValueError):await r.admission_report({"user":"u","api":"u"},costs={"user":1,"api":4})
        assert (await b.statistics())["active"]==0
    run(main())
def test_shared_backend():
    async def main():
        r,b=setup();r.replace("api",AsyncTokenBucket(3,1),lambda req:"u")
        with pytest.raises(ValueError):await r.admission_report({"user":"u","api":"u"})
        assert (await b.statistics())["active"]==0
    run(main())
def test_reset_preflight():
    async def main():
        r,b=setup();ids={"user":"u","api":"u"};await r.admission_report(ids)
        with pytest.raises(PermissionError):await r.reset_selected(ids,actor="a",authorize=lambda a,n,i:n=="user",confirmed=True)
        assert (await b.statistics())["active"]==2
        assert await r.reset_selected(ids,actor="a",authorize=lambda *a:True,confirmed=True)==("user","api")
    run(main())
def test_route():
    r,b=setup();app=FastAPI()
    @app.get("/")
    def endpoint(report=Depends(r.reported_dependency("user",cost=2,expose_remaining=True))):return report
    with TestClient(app) as c:
        response=c.get("/")
        assert response.status_code==200 and response.headers["x-ratelimit-remaining"]=="1"
        response=c.get("/")
        assert response.status_code==429 and response.headers["retry-after"]=="1"
def test_clone():
    r,b=setup();other=r.clone();other.forget("api")
    assert isinstance(other,ReportedRateLimits) and r.has("api")
