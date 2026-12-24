import asyncio
import pytest
from pyweb.cache_singleflight_loader import AsyncSingleFlight

def test_cross_key_cycle_fails_instead_of_deadlocking():
    async def run():
        flight=AsyncSingleFlight()
        async def a():return await flight.load("b",b)
        async def b():return await flight.load("a",a)
        with pytest.raises(RuntimeError,match="Cyclic"):
            await asyncio.wait_for(flight.load("a",a),timeout=1)
        assert not flight.pending()
        assert await flight.load("a",lambda:asyncio.sleep(0,result=3))==3
        await flight.close()
    asyncio.run(run())

def test_independent_leaders_detect_cycle():
    async def run():
        flight=AsyncSingleFlight()
        ready=asyncio.Barrier(2)
        async def a():
            await ready.wait()
            return await flight.load("b",b)
        async def b():
            await ready.wait()
            return await flight.load("a",a)
        rows=await asyncio.wait_for(asyncio.gather(flight.load("a",a),flight.load("b",b),return_exceptions=True),timeout=1)
        assert all(isinstance(r,RuntimeError) for r in rows)
        assert not flight.pending()
    asyncio.run(run())

def test_waiter_budget_released_after_cancellation():
    async def run():
        flight=AsyncSingleFlight(max_waiters=2)
        started=asyncio.Event();release=asyncio.Event()
        async def work():
            started.set();await release.wait();return 42
        a=asyncio.create_task(flight.load("x",work))
        await started.wait()
        b=asyncio.create_task(flight.load("x",work))
        await asyncio.sleep(0)
        with pytest.raises(OverflowError):await flight.load("x",work)
        b.cancel()
        with pytest.raises(asyncio.CancelledError):await b
        c=asyncio.create_task(flight.load("x",work))
        release.set()
        assert await a==await c==42
        assert not flight.pending()
    asyncio.run(run())

def test_noncyclic_nested_load():
    async def run():
        flight=AsyncSingleFlight()
        async def leaf():return 7
        async def root():return await flight.load("leaf",leaf)
        assert await flight.load("root",root)==7
    asyncio.run(run())
