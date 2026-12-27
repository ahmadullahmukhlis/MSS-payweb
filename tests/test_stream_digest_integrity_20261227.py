import asyncio
import hashlib
import os
from io import BytesIO
import pytest
from pyweb import filesystem_stream_digest as d


class Unreadable:
    def read(self, n):
        pytest.fail("invalid expectation must not read the stream")


def test_expected_size_validated_before_read():
    with pytest.raises(ValueError):
        d.verify_stream(Unreadable(), hashlib.sha256(b"x").hexdigest(), expected_size=2, maximum=1)


def test_required_digest_validated_before_read():
    with pytest.raises(ValueError):
        d.require_stream_digest(Unreadable(), d.StreamDigest(1, "invalid"))
    with pytest.raises(ValueError):
        d.require_stream_digest(Unreadable(), d.digest_bytes(b"xx"), maximum=1)


def test_oversized_read_rejected():
    class Broken:
        def read(self, n):
            return b"x"*(n+1)
    with pytest.raises(ValueError, match="requested"):
        d.digest_stream(Broken(), maximum=100, chunk_size=4)


def test_sync_chunk_limit_bounded():
    with pytest.raises(ValueError):
        d.digest_chunks([], max_chunks=1000001)


def test_invalid_inventory_and_duplicate_aliases(tmp_path):
    p=tmp_path/"data"; p.write_bytes(b"abc")
    alias=tmp_path/"alias"; os.link(p,alias)
    for paths in (str(p), {str(p): True}, [p,alias], [tmp_path]):
        with pytest.raises(ValueError):
            d.digest_file_inventory(paths)
    assert d.digest_file_inventory([p]) == {str(p):d.digest_bytes(b"abc")}


def test_async_expected_size_before_iteration():
    async def chunks():
        pytest.fail("invalid expectation must not read chunks")
        yield b""
    with pytest.raises(ValueError):
        asyncio.run(d.require_async_stream_digest(chunks(),d.digest_bytes(b"abc"),maximum=2))


def test_valid_stream_unchanged():
    data=b"abcdef"
    expected=d.digest_bytes(data)
    assert d.require_stream_digest(BytesIO(data),expected,chunk_size=2)==expected
