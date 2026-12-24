import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache,CacheStateChange as Change
from pyweb.cache_async_namespace import AsyncNamespacedCache

def test_mixed_insert_update_remove():
    async def run():
        c=AsyncLocalCache()
        await c.put_many({"a":None,"b":2})
        assert await c.compare_states({"a":Change(True,None,3),"b":Change(True,2,remove=True),"c":Change(False,value=None)})
        assert await c.get_many(["a","b","c"])=={"a":3,"c":None}
    asyncio.run(run())

def test_absent_not_null():
    async def run():
        c=AsyncLocalCache();await c.put("a",None)
        assert not await c.compare_states({"a":Change(False,value=1)})
        assert await c.get_many(["a"])=={"a":None}
    asyncio.run(run())

def test_conflict_leaves_all_selected_values():
    async def run():
        c=AsyncLocalCache();await c.put("a",True)
        assert not await c.compare_states({"b":Change(False,value=3),"a":Change(True,1,2)})
        assert await c.get_many(["a","b"])=={"a":True}
    asyncio.run(run())

def test_keep_expiration():
    async def run():
        clock=[0];c=AsyncLocalCache(clock=lambda:clock[0])
        await c.put("a",1,10);clock[0]=3
        assert await c.compare_states({"a":Change(True,1,2,ttl=None)})
        assert await c.ttl("a")==7
    asyncio.run(run())

def test_expired_key_counts_as_absent():
    async def run():
        clock=[0];c=AsyncLocalCache(clock=lambda:clock[0])
        await c.put("a",1,1);clock[0]=1
        assert await c.compare_states({"a":Change(False,value=2)})
    asyncio.run(run())

def test_default_refuses_eviction():
    async def run():
        c=AsyncLocalCache(max_items=1);await c.put("a",1)
        plan={"b":Change(False,value=2)}
        assert not (await c.preview_states(plan))["capacity"]
        assert not await c.compare_states(plan)
        assert await c.get("a")==1
        assert await c.compare_states(plan,allow_evict=True)
        assert await c.get_many(["a","b"])=={"b":2}
    asyncio.run(run())

def test_deletion_releases_capacity():
    async def run():
        c=AsyncLocalCache(max_items=2);await c.put_many({"a":1,"b":2})
        assert await c.compare_states({"a":Change(True,1,remove=True),"c":Change(False,value=3)})
        assert await c.get_many(["a","b","c"])=={"b":2,"c":3}
    asyncio.run(run())

def test_preview_preserves_recency():
    async def run():
        c=AsyncLocalCache(max_items=2);await c.put_many({"a":1,"b":2})
        assert (await c.preview_states({"a":Change(True,1,3)}))["ready"]
        await c.put("c",3)
        assert await c.get_many(["a","b"])=={"b":2}
    asyncio.run(run())

def test_invalid_plan_preflight():
    async def run():
        c=AsyncLocalCache()
        for change in (Change(False,remove=True),Change(False,ttl=None),Change(1),Change(False,ttl=True)):
            with pytest.raises(ValueError):await c.compare_states({"a":Change(False,value=1),"b":change})
        assert not await c.get_many(["a","b"])
    asyncio.run(run())

def test_namespace_isolation_and_private_preview():
    async def run():
        backend=AsyncLocalCache()
        a,b=[AsyncNamespacedCache(backend,n) for n in ("a","b")]
        await a.put("x",1)
        plan={"x":Change(True,1,2)}
        assert (await a.preview_states(plan))["matches"]=={"x":True}
        assert not await b.compare_states(plan)
        assert await a.compare_states(plan)
        assert await a.get("x")==2 and await b.get("x") is None
    asyncio.run(run())
