import asyncio
import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb.async_named_rate_limits import AsyncNamedRateLimits
from pyweb.rate_limit_async_token_bucket import AsyncTokenBucket

def setup(capacity=2):
    b=AsyncTokenBucket(capacity,1,clock=lambda:0)
    p=AsyncNamedRateLimits(retry_after=17)
    p.register("a",b,lambda r:"user").register("b",b,lambda r:"user")
    return p,b

def test_atomic_denial_does_not_consume():
    async def main():
        p,b=setup()
        await b.acquire(p.key("b","user"),2)
        assert not (await p.atomic_decision({"a":"user","b":"user"}))["allowed"]
        assert (await b.inspect(p.key("a","user"))).remaining==2
    asyncio.run(main())

def test_weighted_atomic():
    async def main():
        p,b=setup(3)
        assert (await p.atomic_decision({"a":"user","b":"user"},costs={"a":2,"b":3}))["allowed"]
        assert (await b.inspect(p.key("a","user"))).remaining==1
        assert (await b.inspect(p.key("b","user"))).remaining==0
    asyncio.run(main())

def test_mixed_backends_rejected():
    p,b=setup();p.replace("b",AsyncTokenBucket(2,1),lambda r:"user")
    with pytest.raises(ValueError):p.atomic_dependencies(["a","b"])

def test_invalid_cost_no_permits():
    async def main():
        p,b=setup()
        with pytest.raises(ValueError):await p.atomic_decision({"a":"user"},costs={"a":True})
        assert (await b.inspect(p.key("a","user"))).remaining==2
    asyncio.run(main())

def test_concurrent_atomic():
    async def main():
        p,b=setup(1)
        rows=await asyncio.gather(*(p.atomic_decision({"a":"user","b":"user"}) for _ in range(20)))
        assert sum(r["allowed"] for r in rows)==1
    asyncio.run(main())

def test_invalid_identity_preflight():
    async def main():
        p,b=setup()
        with pytest.raises(ValueError):await p.atomic_decision({"a":"user","b":""})
        assert (await b.inspect(p.key("a","user"))).remaining==2
    asyncio.run(main())

def test_backend_failure_private():
    class Broken:
        async def allow(self,key):return True
        async def acquire_many(self,keys):raise RuntimeError("private")
    async def main():
        b=Broken();p=AsyncNamedRateLimits().register("a",b,lambda r:"user")
        with pytest.raises(HTTPException) as e:await p.atomic_decision({"a":"user"})
        assert e.value.status_code==503 and e.value.headers["Cache-Control"]=="no-store"
    asyncio.run(main())

def test_nonboolean_failure():
    class Broken:
        async def allow(self,key):return True
        async def acquire_many(self,keys):return 1
    async def main():
        p=AsyncNamedRateLimits().register("a",Broken(),lambda r:"user")
        with pytest.raises(HTTPException) as e:await p.atomic_decision({"a":"user"})
        assert e.value.status_code==503
    asyncio.run(main())

def test_http_dependency():
    p,b=setup(1);app=FastAPI()
    @app.get("/",dependencies=[Depends(p.atomic_dependencies(["a","b"]))])
    def endpoint():return {"ok":True}
    with TestClient(app) as c:
        assert c.get("/").status_code==200
        r=c.get("/")
        assert r.status_code==429 and r.headers["retry-after"]=="17"

def test_registry_replacement_fails_closed():
    p,b=setup();check=p.atomic_dependencies(["a","b"])
    p.replace("b",AsyncTokenBucket(1,1),lambda r:"user")
    async def main():
        with pytest.raises(HTTPException) as e:await check(None)
        assert e.value.status_code==503
        assert (await b.inspect(p.key("a","user"))).remaining==2
    asyncio.run(main())
