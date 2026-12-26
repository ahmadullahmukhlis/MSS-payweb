import asyncio
import pytest
from pyweb.cache_async_local_backend import AsyncLocalCache
from pyweb.cache_async_stale import AsyncStaleCache

def run(fn):asyncio.run(fn())
def setup():
    c=[100];backend=AsyncLocalCache(clock=lambda:c[0])
    return AsyncStaleCache(backend,clock=lambda:c[0]),c
WINDOW={"fresh_seconds":2,"stale_seconds":3}
async def loader():return "new"

def test_windows():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW)
        assert await s.read("x")==("fresh","old")
        c[0]=102;assert await s.read("x")==("stale","old")
        c[0]=105;assert await s.read("x")==("miss",None)
    run(main)

def test_explicit_stale():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW);c[0]=102
        assert await s.get("x","default")=="default"
        assert await s.get("x",allow_stale=True)=="old"
    run(main)

def test_coalescing():
    async def main():
        s,c=setup();calls=[]
        async def load():calls.append(1);await asyncio.sleep(0);return "new"
        assert await asyncio.gather(*(s.remember("x",load,**WINDOW) for _ in range(10)))==["new"]*10
        assert calls==[1]
    run(main)

def test_stale_on_error():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW);c[0]=102
        async def fail():raise RuntimeError()
        assert await s.remember("x",fail,stale_on_error=True,**WINDOW)=="old"
        with pytest.raises(RuntimeError):await s.remember("x",fail,**WINDOW)
    run(main)

def test_expiry_during_error():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW);c[0]=102
        async def fail():c[0]=105;raise RuntimeError()
        with pytest.raises(RuntimeError):await s.remember("x",fail,stale_on_error=True,**WINDOW)
    run(main)

def test_force():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW)
        assert await s.remember("x",loader,force=True,**WINDOW)=="new"
    run(main)

def test_timeout():
    async def main():
        s,c=setup()
        async def slow():await asyncio.sleep(10)
        with pytest.raises(TimeoutError):await s.remember("x",slow,timeout=.01,**WINDOW)
        assert await s.read("x")==("miss",None)
    run(main)

def test_lifetime():
    async def main():
        s,c=setup();await s.put("x",None,**WINDOW);c[0]=101
        assert await s.lifetime("x")=={"state":"fresh","fresh":1,"total":4}
    run(main)

def test_many():
    async def main():
        s,c=setup()
        assert await s.remember_many({"x":loader,"y":loader},**WINDOW)=={"x":"new","y":"new"}
        await s.forget("x");assert await s.read("x")==("miss",None)
    run(main)

def test_cancel_no_fallback():
    async def main():
        s,c=setup();await s.put("x","old",**WINDOW);c[0]=102
        async def fail():raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):await s.remember("x",fail,stale_on_error=True,**WINDOW)
    run(main)
