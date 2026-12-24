import asyncio
import pytest
from pyweb.cache_async_aside import AsyncCacheAside
from pyweb.cache_async_local_backend import AsyncLocalCache

def test_cross_key_cycle_releases_both_locks():
    async def run():
        c=AsyncCacheAside(AsyncLocalCache())
        barrier=asyncio.Barrier(2)
        async def load_a():
            await barrier.wait()
            return await c.remember("b",lambda:asyncio.sleep(0,result=2))
        async def load_b():
            await barrier.wait()
            return await c.remember("a",lambda:asyncio.sleep(0,result=1))
        outcomes=await asyncio.wait_for(asyncio.gather(c.remember("a",load_a),c.remember("b",load_b),return_exceptions=True),timeout=1)
        assert sum(isinstance(v,RuntimeError) and "Cyclic" in str(v) for v in outcomes)==1
        assert c.lifecycle()["active_operations"]==0
        assert c.lifecycle()["active_keys"]==0
        assert await c.remember("third",lambda:asyncio.sleep(0,result=3))==3
    asyncio.run(run())

def test_noncyclic_nested_key_and_same_key_rejection():
    async def run():
        c=AsyncCacheAside(AsyncLocalCache())
        async def outer():
            return await c.remember("other",lambda:asyncio.sleep(0,result=42))
        assert await c.remember("outer",outer)==42
        async with c.key_scope("locked"):
            with pytest.raises(RuntimeError,match="Recursive"):
                await c.get("locked")
        assert c.lifecycle()["active_keys"]==0
    asyncio.run(run())

def test_waiter_cancellation_and_reuse():
    async def run():
        c=AsyncCacheAside(AsyncLocalCache())
        async with c.key_scope("a"):
            task=asyncio.create_task(c.get("a"))
            await asyncio.sleep(0)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
            assert c.lifecycle()["active_operations"]==1
        assert c.lifecycle()["active_operations"]==0
        assert await c.put("a",1)
        assert await c.get("a")==1
        await c.close()
    asyncio.run(run())
