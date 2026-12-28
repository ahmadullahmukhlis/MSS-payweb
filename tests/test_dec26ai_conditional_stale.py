import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_conditional_stale import ConditionalStaleCache,RefreshConflict

W={"fresh_seconds":2,"stale_seconds":3}
async def new():return "new"
def run(coro):return asyncio.run(coro)
def setup(**options):
    now=[100];b=AsyncLocalCache(clock=lambda:now[0],**options)
    return ConditionalStaleCache(b,clock=lambda:now[0]),ConditionalStaleCache(b,clock=lambda:now[0]),now

def test_absent():
    async def main():
        a,b,c=setup();assert await a.remember_conditional("x",new,**W)=="new"
        assert await b.get("x")=="new"
    run(main())
def test_fresh_none():
    async def main():
        a,b,c=setup();await a.put("x",None,**W)
        assert (await b.conditional_refresh("x",lambda:pytest.fail("unexpected"),**W))["state"]=="fresh"
    run(main())
def test_concurrent_write():
    async def main():
        a,b,c=setup();await a.put("x","old",**W);c[0]=102
        async def loader():await b.put("x","winner",**W);return "loser"
        r=await a.conditional_refresh("x",loader,**W)
        assert r["state"]=="concurrent-fresh" and r["value"]=="winner" and await b.get("x")=="winner"
    run(main())
def test_concurrent_insert():
    async def main():
        a,b,c=setup()
        async def loader():await b.put("x","winner",**W);return "loser"
        assert await a.remember_conditional("x",loader,**W)=="winner"
    run(main())
def test_concurrent_delete():
    async def main():
        a,b,c=setup();await a.put("x","old",**W);c[0]=102
        async def loader():await b.forget("x");return "loser"
        with pytest.raises(RefreshConflict):await a.conditional_refresh("x",loader,**W)
        assert await b.read("x")==("miss",None)
    run(main())
def test_no_unrelated_eviction():
    async def main():
        a,b,c=setup(max_items=1);await a.put("other","keep",**W)
        with pytest.raises(RefreshConflict):await a.conditional_refresh("x",new,**W)
        assert await a.get("other")=="keep"
    run(main())
def test_stale_invalidation():
    async def main():
        a,b,c=setup();await a.put("x","old",**W)
        assert not await a.invalidate_if_stale("x")
        c[0]=102
        assert await b.invalidate_if_stale("x") and await a.read("x")==("miss",None)
    run(main())
def test_timeout():
    async def main():
        a,b,c=setup()
        async def loader():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return "late"
        with pytest.raises(TimeoutError):await a.conditional_refresh("x",loader,timeout=.01,**W)
        assert await b.read("x")==("miss",None)
    run(main())
def test_fallback():
    async def main():
        a,b,c=setup();await a.put("x","old",**W);c[0]=102
        async def fail():raise OSError("private")
        assert await a.remember_conditional("x",fail,stale_on_error=True,fallback_errors=(OSError,),**W)=="old"
    run(main())
def test_policy():
    async def main():
        a,b,c=setup()
        with pytest.raises(PermissionError):await a.refresh_authorized("x",new,actor="u",authorize=lambda *a:False,**W)
        assert await b.read("x")==("miss",None)
    run(main())
