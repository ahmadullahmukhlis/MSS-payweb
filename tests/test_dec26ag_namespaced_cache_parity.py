import asyncio
import pytest
from pyweb.cache_async_namespace import AsyncNamespacedCache
from pyweb.cache_async_local_backend import AsyncLocalCache,CacheStateChange

def run(fn):
    async def main():
        backend=AsyncLocalCache()
        try:await fn(AsyncNamespacedCache(backend,"a"),AsyncNamespacedCache(backend,"b"))
        finally:await backend.close()
    asyncio.run(main())

def test_replace():
    async def check(a,b):
        assert not await a.replace("x",1)
        await a.put("x",0);await b.put("x",9)
        assert await a.replace("x",2) and await a.get("x")==2 and await b.get("x")==9
    run(check)

def test_increment():
    async def check(a,b):
        assert await a.increment("x",3,initial=2)==5
        assert await a.increment("x")==6 and not await b.contains("x")
    run(check)

def test_decrement():
    async def check(a,b):
        assert await a.decrement("x",3,initial=10)==7
        with pytest.raises(ValueError):await a.decrement("x",-1)
    run(check)

def test_decrement_batch():
    async def check(a,b):
        await a.put_many({"x":5,"y":8})
        assert await a.decrement_many({"x":2,"y":1})=={"x":3,"y":7}
        with pytest.raises(ValueError):await a.decrement_many({"x":1,"y":True})
        assert await a.get("x")==3
    run(check)

def test_require_none():
    async def check(a,b):
        await a.put("x",None)
        assert await a.require("x") is None
        with pytest.raises(LookupError):await b.require("x")
    run(check)

def test_present_keys():
    async def check(a,b):
        await a.put("x",None);await b.put("y",1)
        assert await a.present_keys(["y","x"])==("x",)
    run(check)

def test_missing_keys():
    async def check(a,b):
        await a.put("x",None)
        assert await a.missing_keys(["z","x","y"])==("z","y")
    run(check)

def test_contains_any():
    async def check(a,b):
        await a.put("x",None)
        assert await a.contains_any(["y","x"]) and not await b.contains_any(["x"])
    run(check)

def test_ttl_many():
    async def check(a,b):
        await a.put("x",1,ttl=30)
        values=await a.ttl_many(["x","y"])
        assert 0<values["x"]<=30 and values["y"] is None
    run(check)

def test_authorized_cas():
    async def check(a,b):
        changes={"x":CacheStateChange(exists=False,value=1,ttl=30),"y":CacheStateChange(exists=False,value=2,ttl=30)}
        with pytest.raises(PermissionError):await a.compare_states_authorized(changes,actor="u",authorize=lambda u,k,c:k=="x")
        assert not await a.contains_any(["x","y"])
        async def allow(*args):return True
        assert await a.compare_states_authorized(changes,actor="u",authorize=allow)
        assert await a.get_many(["x","y"])=={"x":1,"y":2} and not await b.contains_any(["x","y"])
    run(check)
