import asyncio
from io import BytesIO
from pyweb.filesystem_object_manifest import manifest_entry_from_bytes,manifest_verify_async_stream

class Reader(BytesIO):
    async def read(self,size):return super().read(size)

def test_async_verification():
    entry=manifest_entry_from_bytes("report.txt",b"abc")
    assert asyncio.run(manifest_verify_async_stream(entry,Reader(b"abc"),chunk_size=1))
    for data in (b"ab",b"abcd",b"abd"):
        assert not asyncio.run(manifest_verify_async_stream(entry,Reader(data)))
    assert not asyncio.run(manifest_verify_async_stream(entry,Reader(b"abc"),chunk_size=1,max_chunks=2))
