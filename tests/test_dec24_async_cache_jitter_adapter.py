import asyncio
import pytest
from pyweb.cache_expiry_jitter_adapter import AsyncJitteredCache

class Backend:
    def __init__(self):
        self.rows={}
    async def get(self,key,default=None):
        return self.rows.get(key,(default,None))[0]
    async def put(self,key,value,ttl):
        self.rows[key]=(value,ttl)
        return True
    async def forget(self,key):
        return self.rows.pop(key,None) is not None

def test_jitter_bounds_and_native_methods():
    async def run():
        backend=Backend()
        cache=AsyncJitteredCache(backend,spread=10,randbelow=lambda n:n-1)
        assert await cache.put("a",1,3)
        assert backend.rows["a"]==(1,1)
        assert await cache.get("a")==1
        assert await cache.forget("a")
        assert await cache.get("a","missing")=="missing"
    asyncio.run(run())

def test_stable_batch_ttls():
    async def run():
        backend=Backend()
        cache=AsyncJitteredCache(backend)
        plan=await cache.put_many({"a":(1,60),"b":(2,60)},salt="test")
        assert plan["a"]==await cache.put_stable("a",3,60,salt="test")
        assert all(50<=value<=60 for value in plan.values())
    asyncio.run(run())

def test_invalid_plan_never_writes():
    async def run():
        backend=Backend()
        cache=AsyncJitteredCache(backend)
        with pytest.raises(ValueError):
            await cache.put_many({"a":(1,60),"b":(2,0)})
        assert not backend.rows
    asyncio.run(run())

def test_authorization_precedes_writes():
    async def run():
        backend=Backend()
        cache=AsyncJitteredCache(backend)
        async def authorize(actor,key):
            return key=="a"
        with pytest.raises(PermissionError):
            await cache.put_many({"a":(1,60),"b":(2,60)},actor="user",authorize=authorize)
        assert not backend.rows
    asyncio.run(run())

def test_invalid_random_source_prevents_entire_batch():
    async def run():
        backend=Backend()
        values=iter([0,100])
        cache=AsyncJitteredCache(backend,randbelow=lambda n:next(values))
        with pytest.raises(ValueError):
            await cache.put_many({"a":(1,60),"b":(2,60)})
        assert not backend.rows
    asyncio.run(run())
