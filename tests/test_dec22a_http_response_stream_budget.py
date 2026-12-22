import asyncio,hashlib,io,pytest
from pyweb.http_response_stream_budget import *
M={"bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest()}
async def source():yield b"abc"
def test_limit():
    with pytest.raises(ValueError):stream_spool_limit(0)
def test_manifest():
    with pytest.raises(ValueError):stream_expected_manifest(M,max_bytes=2)
def test_stage():
    with stream_stage([b"abc"],M,max_bytes=3) as s:assert s.read()==b"abc"
def test_owned():
    s=io.BytesIO(b"abc");assert b"".join(stream_owned_chunks(s,max_bytes=3))==b"abc" and s.closed
def test_headers():assert stream_manifest_headers(M,max_bytes=3)["Content-Length"]=="3"
def test_response():
    r=stream_verified_spooled_response([b"abc"],M,max_bytes=3);assert r.headers["content-length"]=="3";asyncio.run(r.background())
def test_async_stage():
    s=asyncio.run(stream_async_stage(source(),M,max_bytes=3));assert s.read()==b"abc";s.close()
def test_async_response():
    r=asyncio.run(stream_async_spooled_response(source(),M,max_bytes=3));assert r.headers["content-length"]=="3";asyncio.run(r.background())
def test_matches():assert not stream_manifest_matches([b"abd"],M,max_bytes=3)
def test_require():
    with pytest.raises(ValueError):stream_require_manifest([b"abd"],M,max_bytes=3)
