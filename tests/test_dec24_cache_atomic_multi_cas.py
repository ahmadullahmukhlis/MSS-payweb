import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache

def test_atomic_exchange_and_ttl():
    async def run():
        now=[0]
        cache=AsyncLocalCache(clock=lambda:now[0])
        await cache.put_many({"a":1,"b":2},ttl=10)
        now[0]=5
        assert not await cache.compare_exchange_many({"a":1,"b":3},{"a":4,"b":5})
        assert await cache.get_many(["a","b"])=={"a":1,"b":2}
        assert await cache.compare_exchange_many({"a":1,"b":2},{"a":4,"b":5},ttl=20)
        assert await cache.get_many(["a","b"])=={"a":4,"b":5}
        assert await cache.ttl("a")==20
    asyncio.run(run())

def test_competing_compare_exchange_has_one_winner():
    async def run():
        cache=AsyncLocalCache()
        await cache.put_many({"a":0,"b":0})
        outcomes=await asyncio.gather(*(cache.compare_exchange_many({"a":0,"b":0},{"a":i,"b":i}) for i in range(1,20)))
        assert sum(outcomes)==1
        result=await cache.get_many(["a","b"])
        assert result["a"]==result["b"]!=0
    asyncio.run(run())

def test_compare_delete_all_or_none_and_null():
    async def run():
        cache=AsyncLocalCache()
        await cache.put_many({"a":None,"b":2})
        assert not await cache.compare_delete_many({"a":None,"missing":None})
        assert not await cache.compare_delete_many({"a":None,"b":3})
        assert await cache.get_many(["a","b"])=={"a":None,"b":2}
        assert await cache.compare_delete_many({"a":None,"b":2})
        assert await cache.get_many(["a","b"])=={}
        assert (await cache.statistics())["value_bytes"]==0
    asyncio.run(run())

def test_batch_budget_prevents_mutation():
    async def run():
        cache=AsyncLocalCache(max_bytes=10,max_value_bytes=10)
        await cache.put_many({"a":1,"b":2})
        with pytest.raises(ValueError):
            await cache.compare_exchange_many({"a":1,"b":2},{"a":"12345","b":"12345"})
        assert await cache.get_many(["a","b"])=={"a":1,"b":2}
    asyncio.run(run())

def test_touch_many_expired_and_duplicate():
    async def run():
        now=[0]
        cache=AsyncLocalCache(clock=lambda:now[0])
        await cache.put("a",1,ttl=2)
        await cache.put("b",2,ttl=5)
        now[0]=2
        assert await cache.touch_many(["a","b","missing"],ttl=20)=={"a":False,"b":True,"missing":False}
        assert await cache.ttl("b")==20
        with pytest.raises(ValueError):
            await cache.touch_many(["b","b"])
    asyncio.run(run())

def test_lru_does_not_evict_admitted_replacements():
    async def run():
        cache=AsyncLocalCache(max_items=3,max_bytes=8,max_value_bytes=8)
        await cache.put_many({"a":1,"b":2,"other":3})
        assert await cache.compare_exchange_many({"a":1,"b":2},{"a":"aa","b":"bb"})
        assert await cache.get_many(["a","b","other"])=={"a":"aa","b":"bb"}
    asyncio.run(run())
