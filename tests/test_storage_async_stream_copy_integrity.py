import asyncio
import hashlib
from io import BytesIO
import pytest
from pyweb.filesystem_stream_copy_budget import copy_async_stream

class Source(BytesIO):
    async def read(self,size):return super().read(size)

class Destination(BytesIO):
    async def write(self,data):return super().write(data[:1])

def test_copy():
    target=Destination()
    result=asyncio.run(copy_async_stream(Source(b"abc"),target,chunk_size=2))
    assert target.getvalue()==b"abc"
    assert result=={"bytes_written":3,"chunks":2,"sha256":hashlib.sha256(b"abc").hexdigest()}
    with pytest.raises(ValueError):asyncio.run(copy_async_stream(Source(b"abc"),Destination(),maximum=2))
    with pytest.raises(ValueError):asyncio.run(copy_async_stream(Source(b"abc"),Destination(),chunk_size=1,max_chunks=1))
