import pytest,hashlib,gzip
from pyweb.http_content_encoding_policy import *
D=gzip.compress(b'{"a":1}')
def test_limits():assert gzip_stream_limits(1,2,3)==(1,2,3)
def test_gzip():assert gzip_stream_decode([D[:5],D[5:]])==b'{"a":1}'
def test_identity():assert identity_stream_decode([b"a",b"b"])==b"ab"
def test_body():
    with pytest.raises(ValueError):encoded_stream_body([D],"gzip",maximum=1)
def test_digest():assert stream_digest([D],"gzip")==hashlib.sha256(b'{"a":1}').hexdigest()
def test_verify():assert stream_verify_digest([b"a"],"identity",hashlib.sha256(b"a").hexdigest())==b"a"
def test_json():assert stream_decode_json([D],"gzip")=={"a":1}
def test_request():
    from types import SimpleNamespace as N
    assert stream_encoding_from_request(N(headers=N(getlist=lambda _:["gzip"])))=="gzip"
def test_read():
    import asyncio
    from starlette.requests import Request
    async def receive():return {"type":"http.request","body":D,"more_body":False}
    r=Request({"type":"http","headers":[(b"content-encoding",b"gzip")]},receive)
    assert asyncio.run(stream_decode_request(r))==b'{"a":1}'
def test_dependency():assert callable(stream_body_dependency())
