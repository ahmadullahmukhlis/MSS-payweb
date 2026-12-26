import asyncio
import pytest
from pyweb.http_content_digest_sha256 import digest_async_header,digest_async_require,digest_response_headers,digest_header

async def source(*chunks):
    for chunk in chunks:yield chunk

def test_header_and_verify():
    assert asyncio.run(digest_async_header(source(b"a",b"bc")))==digest_response_headers(b"abc")
    assert asyncio.run(digest_async_require(source(b"abc"),digest_header(b"abc"),expected_length=3))==3
    with pytest.raises(ValueError):asyncio.run(digest_async_require(source(b"abc"),digest_header(b"abd")))
    with pytest.raises(ValueError):asyncio.run(digest_async_require(source(b"abc"),digest_header(b"abc"),expected_length=2))

def test_cleanup():
    closed=[]
    async def data():
        try:yield b"ab"
        finally:closed.append(True)
    with pytest.raises(ValueError):asyncio.run(digest_async_header(data(),maximum=1))
    assert closed==[True]
