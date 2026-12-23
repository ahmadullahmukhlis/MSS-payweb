import asyncio
import gzip
import pytest
from pyweb import http_gzip_request_middleware as m

def test_decode():
    raw=gzip.compress(b"hello")
    assert m.decode_gzip_body(raw,100,10)==b"hello"
    with pytest.raises(ValueError): m.decode_gzip_body(raw,100,2)

def test_scope():
    s=m.rewrite_scope({"headers":[(b"Content-Encoding",b"gzip")]},5)
    assert s["headers"]==[(b"content-length",b"5")]

def test_middleware():
    async def run():
        raw=gzip.compress(b"hello")
        async def receive():return {"type":"http.request","body":raw}
        async def app(scope,receive,send):
            assert (await receive())["body"]==b"hello"
            assert m.encoding_for(scope) is None
        await m.GzipRequestMiddleware(app)({"type":"http","method":"POST","headers":[(b"content-encoding",b"gzip")]},receive,None)
    asyncio.run(run())
