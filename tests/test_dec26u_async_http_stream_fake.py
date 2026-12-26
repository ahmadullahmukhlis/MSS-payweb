import asyncio
import httpx
import pytest
from pyweb.testing_async_http_transport import AsyncHttpFake

def run(fn):asyncio.run(fn())

def test_stream_chunks():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a",b"b"])
            async with f.client.stream("GET","/file") as r:assert [v async for v in r.aiter_raw()]==[b"a",b"b"]
            f.assert_stream_chunks(0,2);f.assert_streams_closed()
    run(main)

def test_early_close():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a",b"b"])
            async with f.client.stream("GET","/file") as r:assert await anext(r.aiter_raw())==b"a"
            f.assert_stream_chunks(0,1);f.assert_streams_closed()
    run(main)

def test_read_error():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a",b"b"],fail_after=1)
            with pytest.raises(httpx.ReadError):
                async with f.client.stream("GET","/file") as r:await r.aread()
            f.assert_stream_chunks(0,1);f.assert_streams_closed()
    run(main)

def test_failure_at_eof():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a"],fail_after=1)
            with pytest.raises(httpx.ReadError):
                async with f.client.stream("GET","/file") as r:await r.aread()
    run(main)

def test_delay_cancel():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a"],delay=1)
            with pytest.raises(TimeoutError):
                async with asyncio.timeout(.01):
                    async with f.client.stream("GET","/file") as r:await r.aread()
            f.assert_streams_closed();f.assert_stream_chunks(0,0)
    run(main)

def test_snapshot():
    async def main():
        async with AsyncHttpFake() as f:
            rows=[b"a"];f.respond_stream("GET","/file",rows);rows[0]=b"b"
            assert (await f.client.get("/file")).content==b"a"
    run(main)

def test_script_order():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond("GET","/file",content=b"a").respond_stream("GET","/file",[b"b"])
            assert (await f.client.get("/file")).content==b"a"
            assert (await f.client.get("/file")).content==b"b"
            f.assert_consumed()
    run(main)

def test_headers_status():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a"],status=206,headers={"Content-Type":"text/plain"})
            r=await f.client.get("/file");assert r.status_code==206 and r.headers["content-type"]=="text/plain"
    run(main)

def test_budget_validation():
    async def main():
        async with AsyncHttpFake() as f:
            with pytest.raises(ValueError):f.respond_stream("GET","/file",[b"x"]*10001)
            with pytest.raises(ValueError):f.respond_stream("GET","/file",[b"a"],fail_after=2)
            assert not f.pending_count()
    run(main)

def test_open_stream_report():
    async def main():
        async with AsyncHttpFake() as f:
            f.respond_stream("GET","/file",[b"a"])
            async with f.client.stream("GET","/file"):
                assert f.stream_report()==({"started":False,"chunks":0,"closed":False},)
                with pytest.raises(AssertionError):f.assert_streams_closed()
            f.assert_streams_closed()
    run(main)
