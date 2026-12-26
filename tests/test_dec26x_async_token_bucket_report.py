import asyncio
import pytest
from pyweb.rate_limit_async_token_bucket import AsyncTokenBucket

def run(fn):asyncio.run(fn())
def test_inspection():
    async def main():
        b=AsyncTokenBucket(3,1,clock=lambda:0)
        result=await b.inspect_many({"a":2,"b":3})
        assert all(x.allowed and x.remaining==3 for x in result.values())
        assert (await b.statistics())["active"]==0
    run(main)
def test_success_report():
    async def main():
        b=AsyncTokenBucket(3,1,clock=lambda:0)
        r=await b.acquire_report({"a":2,"b":3})
        assert r=={"allowed":True,"reason":"allowed","blocked":(),"remaining":{"a":1,"b":0},"retry_after":0}
    run(main)
def test_denial_report():
    async def main():
        b=AsyncTokenBucket(3,1,clock=lambda:0)
        await b.acquire("a",3)
        r=await b.acquire_report({"a":2,"b":1})
        assert not r["allowed"] and r["blocked"]==("a",) and r["retry_after"]==2
        assert r["remaining"]["b"]==3
    run(main)
def test_capacity_report():
    async def main():
        b=AsyncTokenBucket(3,1,maximum_keys=1,clock=lambda:0)
        await b.acquire("a")
        r=await b.acquire_report({"b":1})
        assert r["reason"]=="capacity" and r["retry_after"] is None
    run(main)
def test_refill():
    async def main():
        now=[0];b=AsyncTokenBucket(3,1,clock=lambda:now[0])
        await b.acquire("a",3);now[0]=2
        assert (await b.inspect_many({"a":3}))["a"].retry_after==1
    run(main)
def test_reset_many():
    async def main():
        b=AsyncTokenBucket(3,1)
        await b.acquire_many({"a":1,"b":1})
        assert await b.reset_many(["b","x","a"])==("b","a")
        assert (await b.statistics())["active"]==0
    run(main)
def test_reset_denial_atomic():
    async def main():
        b=AsyncTokenBucket(3,1)
        await b.acquire_many({"a":1,"b":1})
        with pytest.raises(PermissionError):await b.reset_authorized(["a","b"],actor="x",authorize=lambda a,k:k=="a")
        assert (await b.statistics())["active"]==2
    run(main)
def test_async_reset_policy():
    async def main():
        b=AsyncTokenBucket(3,1)
        await b.acquire("a")
        async def allow(a,k):return a=="admin"
        assert await b.reset_authorized(["a"],actor="admin",authorize=allow)==("a",)
    run(main)
def test_invalid_selection():
    async def main():
        b=AsyncTokenBucket(3,1)
        with pytest.raises(ValueError):await b.acquire_report({"a":True})
        with pytest.raises(ValueError):await b.reset_many(["a","a"])
        assert (await b.statistics())["active"]==0
    run(main)
def test_concurrent_reporting():
    async def main():
        b=AsyncTokenBucket(1,1,clock=lambda:0)
        rows=await asyncio.gather(*(b.acquire_report({"a":1}) for _ in range(20)))
        assert sum(r["allowed"] for r in rows)==1
    run(main)
