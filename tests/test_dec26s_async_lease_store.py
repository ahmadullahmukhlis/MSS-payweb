import asyncio
import pytest
from pyweb.cache_async_lease_store import AsyncLeaseStore

def run(fn):asyncio.run(fn())

def test_exclusive():
    async def main():
        s=AsyncLeaseStore();a=await s.acquire("x")
        assert a and await s.acquire("x") is None
    run(main)

def test_concurrent():
    async def main():
        s=AsyncLeaseStore();rows=await asyncio.gather(*(s.acquire("x") for _ in range(20)))
        assert sum(r is not None for r in rows)==1
    run(main)

def test_batch_atomic():
    async def main():
        s=AsyncLeaseStore();await s.acquire("x")
        assert await s.acquire_many(["x","y"]) is None
        assert await s.acquire("y")
    run(main)

def test_expiry_and_stale_release():
    async def main():
        c=[0];s=AsyncLeaseStore(clock=lambda:c[0]);a=await s.acquire("x",ttl=1)
        c[0]=2;b=await s.acquire("x")
        assert b.token!=a.token and not await s.release("x",a.token)
    run(main)

def test_renew():
    async def main():
        c=[0];s=AsyncLeaseStore(clock=lambda:c[0]);a=await s.acquire("x",ttl=1)
        c[0]=.5;b=await s.renew("x",a.token,ttl=5)
        assert b.token==a.token and await s.remaining("x")==5
    run(main)

def test_batch_renew_atomic():
    async def main():
        s=AsyncLeaseStore(clock=lambda:0);a=await s.acquire_many(["x","y"],ttl=5)
        assert await s.renew_many({"x":a["x"].token,"y":"wrong"},ttl=10) is None
        assert await s.remaining("x")==5
    run(main)

def test_capacity():
    async def main():
        s=AsyncLeaseStore(maximum=1);a=await s.acquire("x")
        assert await s.acquire("y") is None
        assert await s.release("x",a.token) and await s.acquire("y")
    run(main)

def test_inventory():
    async def main():
        c=[0];s=AsyncLeaseStore(clock=lambda:c[0]);a=await s.acquire("x",ttl=1)
        assert await s.inventory()=={"x":1}
        assert await s.owns_many({"x":a.token})
        c[0]=1;assert await s.prune()==("x",)
    run(main)

def test_release_atomic():
    async def main():
        s=AsyncLeaseStore();a=await s.acquire_many(["x","y"])
        assert not await s.release_many({"x":a["x"].token,"y":"wrong"})
        assert await s.owns_many({k:v.token for k,v in a.items()})
    run(main)

def test_scope_cleanup():
    async def main():
        s=AsyncLeaseStore()
        with pytest.raises(ValueError):
            async with s.scope(["x","y"]):raise ValueError()
        assert not await s.inventory()
    run(main)
