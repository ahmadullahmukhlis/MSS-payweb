import asyncio
import pytest
from pyweb.cache_async_lease_store import AsyncLeaseStore

def run(fn):asyncio.run(fn())
def test_release_wakes_waiter():
    async def main():
        s=AsyncLeaseStore();a=await s.acquire("x")
        t=asyncio.create_task(s.wait("x",timeout=1,poll=1))
        await asyncio.sleep(0)
        assert await s.release("x",a.token)
        assert (await asyncio.wait_for(t,.5)).token!=a.token
    run(main)
def test_no_partial_acquisition():
    async def main():
        s=AsyncLeaseStore();await s.acquire("x")
        t=asyncio.create_task(s.wait_many(["x","y"],timeout=.05))
        await asyncio.sleep(0)
        assert await s.acquire("y")
        assert await t is None
    run(main)
def test_expiry():
    async def main():
        s=AsyncLeaseStore();a=await s.acquire("x",ttl=.02)
        b=await s.wait("x",timeout=1,poll=.01)
        assert b and b.token!=a.token
    run(main)
def test_immediate_timeout():
    async def main():
        s=AsyncLeaseStore();assert await s.wait("x",timeout=0)
        assert await s.wait("x",timeout=0) is None
    run(main)
def test_cancelled_waiter_removed():
    async def main():
        s=AsyncLeaseStore();await s.acquire("x")
        t=asyncio.create_task(s.wait("x"));await asyncio.sleep(0)
        assert (await s.statistics())["waiters"]==1
        t.cancel()
        with pytest.raises(asyncio.CancelledError):await t
        assert (await s.statistics())["waiters"]==0
    run(main)
def test_waiter_capacity():
    async def main():
        s=AsyncLeaseStore(max_waiters=1);a=await s.acquire("x")
        t=asyncio.create_task(s.wait("x"));await asyncio.sleep(0)
        with pytest.raises(OverflowError):await s.wait("x")
        await s.release("x",a.token);assert await t
    run(main)
def test_global_capacity_wakeup():
    async def main():
        s=AsyncLeaseStore(maximum=1);a=await s.acquire("x")
        t=asyncio.create_task(s.wait("y",timeout=1));await asyncio.sleep(0)
        await s.release("x",a.token);assert await t
    run(main)
def test_scope_mutation_cannot_leak():
    async def main():
        s=AsyncLeaseStore()
        async with s.scope(["a","b"],wait_timeout=.1) as rows:rows.clear()
        assert not await s.inventory()
    run(main)
def test_ownership_guard():
    async def main():
        s=AsyncLeaseStore();a=await s.acquire("x")
        assert await s.require_owned({"x":a.token})
        await s.release("x",a.token)
        with pytest.raises(RuntimeError):await s.require_owned({"x":a.token})
    run(main)
def test_invalid_wait_policy():
    async def main():
        s=AsyncLeaseStore()
        with pytest.raises(ValueError):await s.wait("x",timeout=True)
        with pytest.raises(ValueError):await s.wait("x",poll=0)
    run(main)
