import pytest
import asyncio
from pyweb.http_response_stream_budget import bounded_chunks,bounded_async_chunks
async def source(values):
    for value in values:yield value
async def collect(values,**kw):
    return [v async for v in bounded_async_chunks(source(values),**kw)]

def test_exact_bytes():
    assert list(bounded_chunks([b'a',b'b'],max_bytes=2))==[b'a',b'b']

def test_empty():
    assert list(bounded_chunks([],max_bytes=0))==[]

def test_chunk_cap():
    with pytest.raises(ValueError):list(bounded_chunks([b'',b''],max_bytes=0,max_chunks=1))

def test_byte_cap():
    with pytest.raises(ValueError):list(bounded_chunks([b'ab'],max_bytes=1))

def test_wrong_type():
    with pytest.raises(TypeError):list(bounded_chunks(['a'],max_bytes=1))

def test_sync_cleanup():
    closed=[]
    def gen():
        try:yield b'a';yield b'b'
        finally:closed.append(True)
    g=bounded_chunks(gen(),max_bytes=2);next(g);g.close();assert closed==[True]

def test_async_exact():
    assert asyncio.run(collect([b'a'],max_bytes=1,max_chunks=1))==[b'a']

def test_async_chunk_cap():
    with pytest.raises(ValueError):asyncio.run(collect([b'',b''],max_bytes=0,max_chunks=1))

def test_async_byte_cap():
    with pytest.raises(ValueError):asyncio.run(collect([b'a'],max_bytes=0))

def test_invalid_budget():
    with pytest.raises(ValueError):list(bounded_chunks([],max_bytes=1,max_chunks=True))
