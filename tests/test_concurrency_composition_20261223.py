import asyncio
import pytest
from pyweb.concurrency import Concurrency as C

def test_sync_batch():
    assert C.map_named({"a":2},lambda k,v:k* v)=={"a":"aa"}
    rows=C.map_settled([1,0],lambda v:1/v)
    assert rows[0]["value"]==1
    assert isinstance(rows[1]["error"],ZeroDivisionError)
    assert C.map_reduce([1,2],lambda v:v*2,lambda a,b:a+b,0)==6
    assert C.zip_map([1,2],[3,4],lambda a,b:a+b)==[4,6]
    with pytest.raises(ValueError):
        C.zip_map([1],[1,2],lambda a,b:a+b)

def test_async_batch():
    async def scenario():
        async def named(k,v): return k*v
        async def invert(v): return 1/v
        async def twice(v): return v*2
        async def add(a,b): return a+b
        async def yes(): return True
        async def no(): return False
        assert await C.map_named_async({"a":2},named)=={"a":"aa"}
        rows=await C.map_settled_async([1,0],invert)
        assert rows[0]["value"]==1
        assert isinstance(rows[1]["error"],ZeroDivisionError)
        assert await C.map_reduce_async([1,2],twice,add,0)==6
        assert await C.zip_map_async([1],[2],add)==[3]
        assert not await C.all_async({"a":yes,"b":no})
        assert await C.any_async({"a":yes,"b":no})
    asyncio.run(scenario())
