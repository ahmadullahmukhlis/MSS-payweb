import asyncio
import pytest
from pyweb.rate_limit_async_token_bucket import AsyncTokenBucket

def run(fn):
    asyncio.run(fn())

def test_burst():
    async def main():
        b=AsyncTokenBucket(2,1,clock=lambda:0)
        assert await b.allow("a") and await b.allow("a") and not await b.allow("a")
    run(main)

def test_refill():
    async def main():
        clock=[0];b=AsyncTokenBucket(2,1,clock=lambda:clock[0])
        assert await b.acquire("a",2)
        clock[0]=1;assert await b.allow("a")
    run(main)

def test_cost():
    async def main():
        b=AsyncTokenBucket(3,1,clock=lambda:0)
        assert await b.acquire("a",2)
        assert not await b.acquire("a",2)
    run(main)

def test_atomic_denial():
    async def main():
        b=AsyncTokenBucket(1,1,clock=lambda:0)
        await b.allow("a")
        assert not await b.acquire_many({"a":1,"b":1})
        assert await b.allow("b")
    run(main)

def test_capacity_fail_closed():
    async def main():
        b=AsyncTokenBucket(1,1,maximum_keys=1,clock=lambda:0)
        assert await b.allow("a") and not await b.allow("b")
        assert not await b.allow("a")
    run(main)

def test_prune():
    async def main():
        c=[0];b=AsyncTokenBucket(1,1,maximum_keys=1,clock=lambda:c[0])
        await b.allow("a");c[0]=1
        assert await b.prune()==1 and await b.allow("b")
    run(main)

def test_inspection():
    async def main():
        b=AsyncTokenBucket(2,.5,clock=lambda:0)
        await b.acquire("a",2)
        result=await b.inspect("a")
        assert not result.allowed and result.retry_after==2
    run(main)

def test_concurrent():
    async def main():
        b=AsyncTokenBucket(5,1,clock=lambda:0)
        assert sum(await asyncio.gather(*(b.allow("a") for _ in range(20))))==5
    run(main)

def test_reset():
    async def main():
        b=AsyncTokenBucket(1,1,clock=lambda:0)
        await b.allow("a");assert await b.reset("a")
        assert await b.allow("a")
        assert (await b.statistics())["active"]==1
    run(main)

def test_clock_regression():
    async def main():
        c=[1];b=AsyncTokenBucket(1,1,clock=lambda:c[0])
        await b.allow("a");c[0]=0
        with pytest.raises(ValueError):await b.allow("a")
    run(main)
