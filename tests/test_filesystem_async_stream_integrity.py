import asyncio
import pytest
from pyweb.filesystem_stream_digest import digest_async_chunks,require_async_stream_digest,digest_bytes

async def chunks(*values):
    for value in values:yield value

def test_async_digest():
    expected=digest_bytes(b"abc")
    assert asyncio.run(digest_async_chunks(chunks(b"a",b"bc")))==expected
    assert asyncio.run(require_async_stream_digest(chunks(b"abc"),expected))==expected

def test_invalid():
    with pytest.raises(ValueError):asyncio.run(digest_async_chunks(chunks(b"abc"),maximum=2))
    with pytest.raises(ValueError):asyncio.run(digest_async_chunks(chunks(b"a",b"b"),max_chunks=1))
    with pytest.raises(ValueError):asyncio.run(require_async_stream_digest(chunks(b"x"),digest_bytes(b"y")))
