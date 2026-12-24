import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.async_named_rate_limits import AsyncNamedRateLimits
from pyweb.distributed_rate_limit_route_contract import scoped_key


class Limiter:
    def __init__(self,allowed=True):
        self.keys=[]
        self.allowed=allowed
    async def allow(self,key):
        self.keys.append(key)
        return self.allowed


def test_replacement_during_resolution():
    async def run():
        rates=AsyncNamedRateLimits()
        old,new=Limiter(),Limiter(False)
        async def replacement(request):
            return "new-user"
        async def original(request):
            rates.replace("api",new,replacement)
            return "old-user"
        rates.register("api",old,original)
        dependency=rates.dependency("api")
        assert await dependency(None)
        assert old.keys==[scoped_key("api","old-user")]
        assert new.keys==[]
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            await dependency(None)
        assert exc.value.status_code==429
        assert new.keys==[scoped_key("api","new-user")]
    asyncio.run(run())


def test_multi_policy_snapshot_and_preflight():
    async def run():
        rates=AsyncNamedRateLimits()
        first,second,replacement=Limiter(),Limiter(),Limiter(False)
        async def resolver(request):
            rates.replace("second",replacement,lambda request:"new")
            return "first"
        rates.register("first",first,resolver)
        rates.register("second",second,lambda request:"second")
        assert await rates.dependencies(["first","second"])(None)
        assert first.keys==[scoped_key("first","first")]
        assert second.keys==[scoped_key("second","second")]
        assert not replacement.keys
    asyncio.run(run())


def test_batch_captures_keys_and_policy_before_callbacks():
    async def run():
        rates=AsyncNamedRateLimits()
        second,replacement=Limiter(),Limiter(False)
        identities={"first":"a","second":"b"}
        class First:
            async def allow(self,key):
                rates.replace("second",replacement,lambda request:"new")
                identities["second"]="changed"
                return True
        rates.register("first",First(),lambda request:"a")
        rates.register("second",second,lambda request:"b")
        result=await rates.decisions_async(identities)
        assert result["second"]["allowed"]
        assert second.keys==[scoped_key("second","b")]
        assert not replacement.keys
    asyncio.run(run())


def test_missing_policy_and_resolver_error_fail_closed():
    rates=AsyncNamedRateLimits()
    limiter=Limiter()
    def failure(request):
        raise RuntimeError("private backend information")
    rates.register("api",limiter,failure)
    app=FastAPI()
    @app.get("/",dependencies=[Depends(rates.dependency("api"))])
    def endpoint():
        return {"ok":True}
    client=TestClient(app)
    for _ in range(2):
        response=client.get("/")
        assert response.status_code==503
        assert response.headers["cache-control"]=="no-store"
        assert "private backend" not in response.text
        rates.forget("api")
    assert limiter.keys==[]
