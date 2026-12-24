import asyncio
import hashlib
import pytest
from pyweb.http_response_stream_budget import (
    require_length,require_digest,coalesce_chunks,split_chunks,observed_chunks,
    slice_chunks,write_chunks,async_require_length,async_require_digest,
    async_coalesce_chunks,async_slice_chunks,async_nonempty_chunks,async_observed_chunks,
)
DIGEST=hashlib.sha256(b"abcdef").hexdigest()

@pytest.mark.parametrize("wrap",[
    lambda s:require_length(s,expected=6,max_bytes=6),
    lambda s:require_digest(s,DIGEST,max_bytes=6),
    lambda s:coalesce_chunks(s,chunk_size=2,max_bytes=6),
    lambda s:split_chunks(s,chunk_size=2,max_bytes=6),
    lambda s:observed_chunks(s,lambda n:None,max_bytes=6),
    lambda s:slice_chunks(s,0,6,max_bytes=6),
])
def test_sync_close_propagates(wrap):
    closed=[]
    def source():
        try:
            yield b"abc"
            yield b"def"
        finally:
            closed.append(True)
    original=source()
    output=wrap(original)
    next(output)
    output.close()
    assert closed==[True]

@pytest.mark.parametrize("wrap",[
    lambda s:async_require_length(s,expected=6,max_bytes=6),
    lambda s:async_require_digest(s,DIGEST,max_bytes=6),
    lambda s:async_coalesce_chunks(s,chunk_size=2,max_bytes=6),
    lambda s:async_slice_chunks(s,0,6,max_bytes=6),
    lambda s:async_nonempty_chunks(s,max_bytes=6),
    lambda s:async_observed_chunks(s,lambda n:None,max_bytes=6),
])
def test_async_close_propagates(wrap):
    async def run():
        closed=[]
        async def source():
            try:
                yield b"abc"
                yield b"def"
            finally:
                closed.append(True)
        original=source()
        output=wrap(original)
        await anext(output)
        await output.aclose()
        assert closed==[True]
    asyncio.run(run())

def test_writer_failure_closes_source():
    closed=[]
    def source():
        try:
            yield b"abc"
            yield b"def"
        finally:
            closed.append(True)
    class Writer:
        def write(self,chunk):
            return 0
    original=source()
    with pytest.raises(OSError):
        write_chunks(Writer(),original,max_bytes=6)
    assert closed==[True]

def test_sync_async_observer_rejected():
    async def observer(total):
        pass
    with pytest.raises(TypeError):
        list(observed_chunks([b"a"],observer,max_bytes=1))
