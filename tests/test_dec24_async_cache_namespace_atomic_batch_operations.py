import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_namespace import AsyncNamespacedCache

def test_atomic_batch_operations_isolate_namespaces():
    async def run():
        backend=AsyncLocalCache()
        a,b=AsyncNamespacedCache(backend,"a"),AsyncNamespacedCache(backend,"b")
        assert await a.add_many({"x":1,"y":None})
        assert not await a.add_many({"x":2,"z":3})
        assert await a.get_many(["z"])=={}
        assert await b.add_many({"x":99})
        assert not await a.compare_exchange_many({"x":2,"y":None},{"x":3,"y":4})
        assert await a.compare_exchange_many({"x":1,"y":None},{"x":3,"y":4})
        assert not await a.compare_delete_many({"x":3,"y":9})
        assert await a.compare_delete_many({"x":3,"y":4})
        assert await b.get("x")==99
    asyncio.run(run())

def test_pull_and_expiration():
    async def run():
        clock=[0]
        a=AsyncNamespacedCache(AsyncLocalCache(clock=lambda:clock[0]),"a")
        await a.add_many({"x":1,"y":None},ttl=10)
        clock[0]=3
        assert await a.touch_many(["x","missing"],ttl=20)=={"x":True,"missing":False}
        assert await a.ttl("x")==20
        assert await a.pull_many(["x","missing"],require_all=True) is None
        assert await a.pull_many(["x","y"],require_all=True)=={"x":1,"y":None}
    asyncio.run(run())

def test_increment_and_presence():
    async def run():
        a=AsyncNamespacedCache(AsyncLocalCache(),"a")
        assert await a.increment_many({"x":2,"y":-1},initial=5)=={"x":7,"y":4}
        assert await a.peek_many(["y","missing"])=={"y":4}
        assert await a.lookup_report(["x","missing"])=={"hits":{"x":7},"missing":("missing",)}
        assert await a.require_many(["y"])=={"y":4}
        assert await a.contains_all(["x","y"])
        assert not await a.contains_all(["x","missing"])
        with pytest.raises(LookupError):await a.require_many(["missing"])
        with pytest.raises(ValueError):await a.compare_exchange_many({"x":7},{"other":2})
        assert await a.get("x")==7
    asyncio.run(run())
