import asyncio
import pytest
from pyweb.http_client_async_registry import AsyncHttpClients
from pyweb.http_client_async import AsyncServiceHttp

def run(fn):asyncio.run(fn())
async def setup():
    r=AsyncHttpClients()
    await r.register_many({n:lambda:AsyncServiceHttp("https://example.test") for n in ("a","b","c")})
    return r

def test_close_batch():
    async def main():
        async with await setup() as r:
            await r.client("a")
            assert await r.close_many_when_idle(["a","b"])=={"a":True,"b":False}
            assert await r.names()==("a","b","c")
    run(main)

def test_wait_all():
    async def main():
        async with await setup() as r:
            async with r.borrow("a"):
                task=asyncio.create_task(r.close_many_when_idle(["a","b"]))
                await asyncio.sleep(0)
                with pytest.raises(RuntimeError):await r.client("b")
                assert not task.done()
                async with r.borrow("c"):pass
            assert await task=={"a":True,"b":False}
    run(main)

def test_timeout_releases_flags():
    async def main():
        async with await setup() as r:
            async with r.borrow("a"):
                with pytest.raises(TimeoutError):await r.close_many_when_idle(["a","b"],timeout=.01)
                assert not any(v["draining"] for v in (await r.usage()).values())
                async with r.borrow("b"):pass
    run(main)

def test_cancel_releases_flags():
    async def main():
        async with await setup() as r:
            async with r.borrow("a"):
                task=asyncio.create_task(r.close_many_when_idle(["a","b"]))
                await asyncio.sleep(0);task.cancel()
                with pytest.raises(asyncio.CancelledError):await task
                assert not any(v["draining"] for v in (await r.usage()).values())
    run(main)

def test_preflight():
    async def main():
        async with await setup() as r:
            a=await r.client("a")
            with pytest.raises(KeyError):await r.close_many_when_idle(["a","unknown"])
            assert not a.client.is_closed
    run(main)

def test_unregister():
    async def main():
        async with await setup() as r:
            await r.client("a")
            assert await r.unregister_many_when_idle(["a","b"])==("a","b")
            assert await r.names()==("c",)
    run(main)

def test_replace():
    async def main():
        async with await setup() as r:
            old=await r.client("a")
            await r.replace_many_when_idle({"a":lambda:AsyncServiceHttp("https://other.test"),"b":lambda:AsyncServiceHttp("https://other.test")})
            assert old.client.is_closed
            assert (await r.client("a")).base=="https://other.test"
            assert (await r.client("b")).base=="https://other.test"
    run(main)

def test_invalid_factory_preflight():
    async def main():
        async with await setup() as r:
            old=await r.client("a")
            with pytest.raises(ValueError):await r.replace_many_when_idle({"a":None})
            assert not old.client.is_closed
    run(main)

def test_overlap():
    async def main():
        async with await setup() as r:
            async with r.borrow("a"):
                task=asyncio.create_task(r.close_many_when_idle(["a","b"]))
                await asyncio.sleep(0)
                with pytest.raises(RuntimeError):await r.unregister_many_when_idle(["b","c"])
                assert not (await r.usage())["c"]["draining"]
            await task
    run(main)

def test_retry_borrow():
    async def main():
        async with await setup() as r:
            service=await r.client("a")
            async def retry(*args,**options):
                assert (await r.usage())["a"]["active"]==1
                return "ok"
            service.retry_request=retry
            assert await r.retry_request("a","GET","/")== "ok"
            assert (await r.usage())["a"]["active"]==0
    run(main)
