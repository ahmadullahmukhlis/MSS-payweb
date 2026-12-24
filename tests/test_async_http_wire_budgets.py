import asyncio
import hashlib
import gzip
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp

class Stream(httpx.AsyncByteStream):
    def __init__(self,chunks):
        self.chunks=chunks
        self.closed=False
        self.reads=0
    async def __aiter__(self):
        for chunk in self.chunks:
            self.reads+=1
            yield chunk
    async def aclose(self):self.closed=True

def test_identity_stream_and_digest():
    async def run():
        stream=Stream([b"ab",b"cd"])
        def handler(request):
            assert request.headers["accept-encoding"]=="identity"
            return httpx.Response(200,headers={"content-length":"4"},stream=stream)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            service=AsyncServiceHttp("https://example.test",client=http)
            assert await service.get_verified("/file",hashlib.sha256(b"abcd").hexdigest())==b"abcd"
            assert stream.closed
    asyncio.run(run())

@pytest.mark.parametrize("headers",[
    {"content-encoding":"gzip"},
    {"content-length":"9"},
    [("content-length","4"),("content-length","4")],
    {"content-length":"4","transfer-encoding":"chunked"},
])
def test_reject_before_stream_read(headers):
    async def run():
        stream=Stream([gzip.compress(b"abcd")])
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda r:httpx.Response(200,headers=headers,stream=stream))) as http:
            with pytest.raises(ValueError):
                await AsyncServiceHttp("https://example.test",client=http).get_bytes("/file",maximum=4)
            assert stream.reads==0 and stream.closed
    asyncio.run(run())

@pytest.mark.parametrize("chunks,headers,options",[
    ([b"ab"],{"content-length":"3"},{}),
    ([b"abcd"],{"content-length":"3"},{}),
    ([b"ab",b"cd"],{},{"maximum":3}),
    ([b"a",b"b"],{},{"max_chunks":1}),
])
def test_stream_budgets(chunks,headers,options):
    async def run():
        stream=Stream(chunks)
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda r:httpx.Response(200,headers=headers,stream=stream))) as http:
            with pytest.raises(ValueError):
                await AsyncServiceHttp("https://example.test",client=http).get_bytes("/file",**options)
            assert stream.closed
    asyncio.run(run())

@pytest.mark.parametrize("body",[b'{"x":1e999}',b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'])
def test_strict_json(body):
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda r:httpx.Response(200,content=body))) as http:
            with pytest.raises(ValueError):
                await AsyncServiceHttp("https://example.test",client=http).get_json("/file")
    asyncio.run(run())

def test_multiple_body_formats_preflight():
    async def run():
        def handler(request):pytest.fail("Request must not be sent")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            service=AsyncServiceHttp("https://example.test",client=http)
            with pytest.raises(ValueError):await service.request("post","/file",json={},content=b"x")
    asyncio.run(run())
