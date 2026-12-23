import asyncio
import pytest
import httpx
from pyweb import http_client_async as m
def run(coro):return asyncio.run(coro)
def fake():
    return httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'path':r.url.path})))

def test_init():
    with pytest.raises(ValueError):m.AsyncServiceHttp('https://user:pass@example.test')

def test_with_headers():
    async def check():
        async with fake() as c:
            a=m.AsyncServiceHttp('https://example.test',client=c);assert a.with_headers({'Accept':'application/json'}).headers['accept']=='application/json' and 'accept' not in a.headers
    run(check())

def test_with_token():
    async def check():
        async with fake() as c:assert m.AsyncServiceHttp('https://example.test',client=c).with_token('abc').headers['authorization']=='Bearer abc'
    run(check())

def test_with_timeout():
    async def check():
        async with fake() as c:assert m.AsyncServiceHttp('https://example.test',client=c).with_timeout(2).timeout_seconds==2
    run(check())

def test_request():
    async def check():
        async with fake() as c:
            a=m.AsyncServiceHttp('https://example.test',client=c);assert (await a.request('GET','/items')).json()=={'path':'/items'}
    run(check())

def test_stream():
    async def check():
        async with fake() as c:
            a=m.AsyncServiceHttp('https://example.test',client=c)
            async with a.stream('/x',maximum=100) as (response,chunks):assert b''.join([p async for p in chunks])==response.content
    run(check())

def test_get_bytes():
    async def check():
        async with fake() as c:assert b'/x' in await m.AsyncServiceHttp('https://example.test',client=c).get_bytes('/x')
    run(check())

def test_get_json():
    async def check():
        async with fake() as c:assert await m.AsyncServiceHttp('https://example.test',client=c).get_json('/x')=={'path':'/x'}
    run(check())

def test_get_many():
    async def check():
        async with fake() as c:assert set(await m.AsyncServiceHttp('https://example.test',client=c).get_many(['/a','/b']))=={'/a','/b'}
    run(check())

def test_close():
    async def check():
        a=m.AsyncServiceHttp('https://example.test');await a.close();assert a.client.is_closed
    run(check())
