import asyncio
import pytest
from pyweb import http_content_digest_middleware as m
from pyweb.http_content_digest_sha256 import digest_header
def test_verified():
    async def run():
        body=b"test"
        scope={"type":"http","method":"POST","headers":[(b"content-digest",digest_header(body).encode())]}
        async def receive():return {"type":"http.request","body":body}
        assert await m.read_verified_body(scope,receive)==body
        scope["headers"]=[(b"content-digest",digest_header(b"other").encode())]
        with pytest.raises(ValueError):await m.read_verified_body(scope,receive)
    asyncio.run(run())
def test_headers():
    with pytest.raises(ValueError):m.request_digest([])
    assert m.request_digest([],required=False) is None
