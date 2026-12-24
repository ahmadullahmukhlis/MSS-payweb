import asyncio
import pytest
from pyweb.cache_bulk_read_through import AsyncBulkCache
from pyweb.cache_async_local_backend import AsyncLocalCache

def test_native_read_through_order_and_null_hits():
    async def run():
        backend=AsyncLocalCache()
        await backend.put("a",None)
        calls=[]
        async def load(keys):
            calls.append(keys)
            return {"b":2}
        cache=AsyncBulkCache(backend)
        result=await cache.get_many(["b","a","b"],load,validate=lambda k,v:True)
        assert list(result.items())==[("b",2),("a",None)]
        assert calls==[("b",)]
        assert await backend.get("b")==2
    asyncio.run(run())

def test_invalid_hits_reloaded_and_refresh():
    async def run():
        backend=AsyncLocalCache()
        await backend.put("a","bad")
        cache=AsyncBulkCache(backend)
        async def load(keys):
            return dict.fromkeys(keys,3)
        assert await cache.get_many(["a"],load,validate=lambda k,v:type(v) is int)=={"a":3}
        assert await cache.get_many(["a"],load,validate=lambda k,v:True,refresh=True)=={"a":3}
    asyncio.run(run())

def test_authorization_precedes_backend_access():
    class Backend:
        async def get_many(self,keys):
            pytest.fail("Unauthorized lookup")
        async def put_many(self,*args,**kwargs):
            pytest.fail("Unauthorized write")
    with pytest.raises(PermissionError):
        asyncio.run(AsyncBulkCache(Backend()).get_many(["a"],lambda k:{},validate=lambda k,v:True,actor="u",authorize=lambda a,k:False))

def test_load_budget_and_validation_precede_write():
    async def run():
        backend=AsyncLocalCache()
        cache=AsyncBulkCache(backend)
        with pytest.raises(ValueError,match="budget"):
            await cache.get_many(["a"],lambda k:pytest.fail("loader"),validate=lambda k,v:True,max_load=0)
        with pytest.raises(ValueError):
            await cache.get_many(["a","b"],lambda k:{"a":1,"b":None},validate=lambda k,v:v is not None)
        assert await backend.get_many(["a","b"])=={}
    asyncio.run(run())

def test_timeout_cancels_loading_without_population():
    async def run():
        backend=AsyncLocalCache()
        async def load(keys):
            await asyncio.sleep(10)
        with pytest.raises(TimeoutError):
            await AsyncBulkCache(backend).get_with_timeout(["a"],load,seconds=.001,validate=lambda k,v:True)
        assert await backend.get_many(["a"])=={}
    asyncio.run(run())

def test_require_cached_and_invalid_inventory():
    async def run():
        cache=AsyncBulkCache(AsyncLocalCache())
        assert await cache.require_cached([])=={}
        with pytest.raises(LookupError):
            await cache.require_cached(["missing"])
        with pytest.raises(ValueError):
            await cache.lookup(iter(["a"]*501))
    asyncio.run(run())
