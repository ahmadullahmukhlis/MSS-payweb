import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache

def test_json_roundtrip_rejects_lossy_inputs():
    async def run():
        cache=AsyncLocalCache()
        for value in ({1:"x"},(1,2),{"nested":{1:"x"}},{"x":float("nan")}):
            with pytest.raises(ValueError):await cache.put("x",value)
        assert (await cache.statistics())["items"]==0
        assert await cache.put("x",{"nested":[1,None,True]})
        assert await cache.get("x")=={"nested":[1,None,True]}
    asyncio.run(run())

def test_get_many_touch_and_compare_delete():
    async def run():
        clock=[0]
        c=AsyncLocalCache(clock=lambda:clock[0])
        await c.put_many({"a":None,"b":{"x":1}},ttl=2)
        assert await c.get_many(["b","missing","a"])=={"b":{"x":1},"a":None}
        with pytest.raises(ValueError):await c.get_many(["a","a"])
        clock[0]=1
        assert await c.touch("b",ttl=4)
        assert not await c.touch("missing")
        assert not await c.compare_delete("b",{"x":2})
        clock[0]=2
        assert await c.get_many(["a","b"])=={"b":{"x":1}}
        assert await c.ttl("b")==3
        assert await c.compare_delete("b",{"x":1})
        assert not await c.compare_delete("b",{"x":1})
        assert (await c.statistics())["value_bytes"]==0
    asyncio.run(run())

def test_compare_delete_concurrent_single_winner():
    async def run():
        c=AsyncLocalCache()
        await c.put("k","value")
        results=await asyncio.gather(*(c.compare_delete("k","value") for _ in range(10)))
        assert sum(results)==1
    asyncio.run(run())
