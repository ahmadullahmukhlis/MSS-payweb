import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_namespace import AsyncNamespacedCache


def test_isolated_namespaces():
    async def run():
        backend=AsyncLocalCache()
        a,b=(AsyncNamespacedCache(backend,n) for n in ("a","b"))
        await a.put("x",1)
        assert await b.get("x") is None
        await b.put("x",2)
        assert await a.get("x")==1
    asyncio.run(run())


def test_child_namespace():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        b=a.child("b")
        await b.put("x",1)
        assert await a.get("x") is None
        assert await a.child("b").get("x")==1
    asyncio.run(run())


def test_private_key_and_null_presence():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"tenant")
        assert "private" not in a.key("private")
        assert not await a.contains("private")
        await a.put("private",None)
        assert await a.contains("private")
    asyncio.run(run())


def test_add_and_pull():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        assert await a.add("x",1)
        assert not await a.add("x",2)
        assert await a.pull("x")==1
        assert await a.pull("x",3)==3
    asyncio.run(run())


def test_batch_remapping():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        assert await a.put_many({"x":1,"y":None})==2
        assert await a.get_many(["y","missing","x"])=={"y":None,"x":1}
    asyncio.run(run())


def test_batch_invalid_preflight():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        with pytest.raises(ValueError):await a.put_many({"x":1,"":2})
        assert not await a.contains("x")
        with pytest.raises(ValueError):await a.get_many(["x","x"])
    asyncio.run(run())


def test_compare_operations():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        await a.put("x",1)
        assert not await a.compare_exchange("x",2,3)
        assert await a.compare_exchange("x",1,3)
        assert await a.compare_delete("x",3)
        assert not await a.contains("x")
    asyncio.run(run())


def test_ttl_touch():
    async def run():
        clock=[0]
        a=AsyncNamespacedCache(AsyncLocalCache(clock=lambda:clock[0]),"a")
        await a.put("x",1,10)
        clock[0]=2
        assert await a.ttl("x")==8
        assert await a.touch("x",20)
        assert await a.ttl("x")==20
    asyncio.run(run())


def test_forget_batch():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        await a.put("x",1)
        assert await a.forget_many(["x","y"])=={"x":True,"y":False}
        assert not await a.forget("x")
    asyncio.run(run())


def test_missing_backend_capability():
    class Backend:
        async def get(self,*args):return None
        async def put(self,*args):pass
        async def forget(self,*args):pass
    async def run():
        a=AsyncNamespacedCache(Backend(),"a")
        with pytest.raises(NotImplementedError):await a.add("x",1)
        with pytest.raises(ValueError):await a.put("x",1,True)
    asyncio.run(run())
