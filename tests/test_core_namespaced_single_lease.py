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
        row=await n.acquire("a")
        assert row is not None
        assert await n.renew("a","wrong-token") is None
        renewed=await n.renew("a",row.token,ttl=120)
        assert renewed is not None and renewed.token==row.token
        assert renewed.expires_at>row.expires_at
    asyncio.run(run())
def test_release():
    async def run():
        n=NamespacedLeases(AsyncLeaseStore(),"test")
        row=await n.acquire("a")
        assert row is not None
        assert await n.release("a","wrong-token") is False
        assert (await n.inspect("a"))["held"]
        assert await n.release("a",row.token) is True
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
