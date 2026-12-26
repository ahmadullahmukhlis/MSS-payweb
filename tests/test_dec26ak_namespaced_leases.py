import asyncio
import pytest
from pyweb.cache_async_lease_store import AsyncLeaseStore
from pyweb.cache_async_lease_namespace import NamespacedLeases

def run(fn):asyncio.run(fn())

def setup(**options):
    s=AsyncLeaseStore(**options)
    return NamespacedLeases(s,"a"),NamespacedLeases(s,"b")

def test_isolation():
    async def main():
        a,b=setup()
        x=await a.acquire("x");y=await b.acquire("x")
        assert x and y and x.token!=y.token
    run(main)
def test_atomic_acquire():
    async def main():
        a,b=setup()
        await a.acquire("x")
        assert await a.acquire_many(["x","y"]) is None
        assert await a.acquire("y")
    run(main)
def test_wait():
    async def main():
        a,b=setup()
        x=await a.acquire("x")
        task=asyncio.create_task(a.wait_many(["x","y"],timeout=1))
        await asyncio.sleep(0)
        assert await a.release_many({"x":x.token})
        assert set(await task)=={"x","y"}
    run(main)
def test_renew():
    async def main():
        now=[0];a,b=setup(clock=lambda:now[0])
        x=await a.acquire("x",ttl=5);now[0]=1
        assert (await a.renew_many({"x":x.token},ttl=10))["x"].expires_at==11
        assert await b.renew_many({"x":x.token}) is None
    run(main)
def test_partial_release():
    async def main():
        a,b=setup()
        rows=await a.acquire_many(["x","y"])
        assert await a.release_owned_many({"x":rows["x"].token,"y":"wrong"})==("x",)
        assert (await a.inspect_many(["x","y"]))["y"]["held"]
    run(main)
def test_wrong_namespace():
    async def main():
        a,b=setup()
        x=await a.acquire("x");await b.acquire("x")
        assert not await b.release_many({"x":x.token})
        with pytest.raises(RuntimeError):await b.require_owned({"x":x.token})
        assert await a.require_owned({"x":x.token})
    run(main)
def test_inspect():
    async def main():
        now=[0];a,b=setup(clock=lambda:now[0])
        await a.acquire("x",ttl=10);now[0]=2
        assert await a.inspect_many(["x","y"])=={"x":{"held":True,"remaining":8},"y":{"held":False,"remaining":0}}
        assert not (await b.inspect_many(["x"]))["x"]["held"]
    run(main)
def test_scope_cleanup():
    async def main():
        a,b=setup()
        with pytest.raises(ValueError):
            async with a.scope(["x","y"]) as rows:
                rows.clear()
                raise ValueError()
        assert (await a.scope_report(["x","y"]))["available"]==("x","y")
    run(main)
def test_shared_capacity():
    async def main():
        a,b=setup(maximum=1)
        await a.acquire("x")
        assert await b.acquire("x") is None
    run(main)
def test_validation():
    async def main():
        a,b=setup()
        with pytest.raises(ValueError):await a.acquire_many(["x","x"])
        with pytest.raises(ValueError):NamespacedLeases(a.store,"")
        assert (await a.store.statistics())["active"]==0
    run(main)
