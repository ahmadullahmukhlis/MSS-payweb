import asyncio
from pyweb.cache_async_lease_namespace import NamespacedLeases
from pyweb.cache_async_lease_store import AsyncLeaseStore
def test_wait():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        assert await n.wait("a") is not None
    asyncio.run(run())
def test_renew():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        token=await n.acquire("a")
        assert await n.renew("a",token) is not None
    asyncio.run(run())
def test_release():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        token=await n.acquire("a")
        await n.release("a",token)
        assert not (await n.inspect("a"))["held"]
    asyncio.run(run())
def test_inspect():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        assert not (await n.inspect("a"))["held"]
    asyncio.run(run())
def test_hold():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        async with n.hold("a") as token:assert token is not None
        assert not (await n.inspect("a"))["held"]
    asyncio.run(run())
