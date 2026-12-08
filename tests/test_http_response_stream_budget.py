import asyncio,pytest
from pyweb.http_response_stream_budget import bounded_chunks,bounded_async_chunks

def test_sync():
    assert b"".join(bounded_chunks([b"a",b"bc"],max_bytes=3))==b"abc"
    with pytest.raises(ValueError):list(bounded_chunks([b"abc"],max_bytes=2))

def test_async():
    async def source():
        yield b"a"
        yield b"b"
    async def run():
        return [chunk async for chunk in bounded_async_chunks(source(),max_bytes=2)]
    assert asyncio.run(run())==[b"a",b"b"]
