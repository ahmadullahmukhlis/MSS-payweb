import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_stale import AsyncStaleCache
W={"fresh_seconds":2,"stale_seconds":3}
def setup():
    now=[100]
    return AsyncStaleCache(AsyncLocalCache(clock=lambda:now[0]),clock=lambda:now[0]),now
async def loader():return "new"
async def fail():raise OSError("private")
def run(fn):asyncio.run(fn())
def test_fresh_report():
    async def main():
        s,c=setup();await s.put("x",None,**W)
        assert await s.remember_report("x",fail,**W)=={"state":"fresh","value":None,"error_type":None}
    run(main)
def test_refresh_report():
    async def main():
        s,c=setup()
        assert await s.remember_report("x",loader,**W)=={"state":"refreshed","value":"new","error_type":None}
    run(main)
def test_specific_fallback():
    async def main():
        s,c=setup();await s.put("x","old",**W);c[0]=102
        assert await s.remember_report("x",fail,stale_on_error=True,fallback_errors=(OSError,),**W)=={"state":"stale","value":"old","error_type":"OSError"}
    run(main)
def test_nonmatching_error():
    async def main():
        s,c=setup();await s.put("x","old",**W);c[0]=102
        with pytest.raises(OSError):await s.remember_report("x",fail,stale_on_error=True,fallback_errors=(TimeoutError,),**W)
    run(main)
def test_expired_fallback():
    async def main():
        s,c=setup();await s.put("x","old",**W);c[0]=105
        with pytest.raises(OSError):await s.remember_report("x",fail,stale_on_error=True,fallback_errors=(OSError,),**W)
    run(main)
def test_inventory():
    async def main():
        s,c=setup();await s.put("a",1,**W);c[0]=102;await s.put("b",None,**W)
        assert await s.freshness_report(["a","b","c"])=={"fresh":("b",),"stale":("a",),"miss":("c",)}
        assert await s.get_many(["a","b","c"])=={"b":None}
        assert await s.get_many(["a","b","c"],allow_stale=True)=={"a":1,"b":None}
    run(main)
def test_settled_batch():
    async def main():
        s,c=setup();r=await s.refresh_report({"a":loader,"b":fail},settled=True,**W)
        assert r["a"]["state"]=="refreshed" and r["b"]=={"state":"failed","value":None,"error_type":"OSError"}
    run(main)
def test_force_report():
    async def main():
        s,c=setup();await s.put("a","old",**W)
        assert (await s.refresh_report({"a":loader},force=True,**W))["a"]["state"]=="refreshed"
    run(main)
def test_validate_before_loading():
    async def main():
        s,c=setup()
        async def unexpected():pytest.fail("Unexpected loader")
        with pytest.raises(ValueError):await s.refresh_report({"a":unexpected},fallback_errors=(BaseException,),**W)
        with pytest.raises(ValueError):await s.read_many(["a","a"])
    run(main)
def test_cancellation_propagates():
    async def main():
        s,c=setup()
        async def stop():raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):await s.refresh_report({"a":stop},settled=True,**W)
    run(main)
