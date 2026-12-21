from pyweb import http_response_stream_budget as m
import asyncio,hashlib,io
import pytest
async def chunks():
    yield b'a'
    yield b'bc'
digest=hashlib.sha256(b'abc').hexdigest()

def test_async_require_length():
    assert _collect(m.async_require_length(chunks(),expected=3,max_bytes=3))==[b'a',b'bc']

def test_async_require_digest():
    assert _collect(m.async_require_digest(chunks(),digest,max_bytes=3))==[b'a',b'bc']

def test_async_collect_verified():
    assert asyncio.run(m.async_collect_verified(chunks(),digest,max_bytes=3))==b'abc'

def test_async_nonempty_chunks():
    assert _collect(m.async_nonempty_chunks(chunks(),max_bytes=3))==[b'a',b'bc']

def test_async_coalesce_chunks():
    assert _collect(m.async_coalesce_chunks(chunks(),chunk_size=2,max_bytes=3))==[b'ab',b'c']

def test_async_slice_chunks():
    assert _collect(m.async_slice_chunks(chunks(),1,3,max_bytes=3))==[b'bc']

def test_async_observed_chunks():
    assert _observed()==[1,3]

def test_async_write_verified():
    assert _write()==(3,b'abc')

def test_async_stream_response():
    assert m.async_stream_response(chunks(),max_bytes=3).headers['cache-control']=='no-store'

def test_async_verified_response():
    assert asyncio.run(m.async_verified_response(chunks(),digest,max_bytes=3)).body==b'abc'

def _collect(iterator):
    async def run(): return [v async for v in iterator]
    return asyncio.run(run())
def _observed():
    seen=[];_collect(m.async_observed_chunks(chunks(),seen.append,max_bytes=3));return seen
def _write():
    out=io.BytesIO();size=asyncio.run(m.async_write_verified(out,chunks(),digest,max_bytes=3));return size,out.getvalue()
def test_no_write_on_mismatch():
    out=io.BytesIO()
    with pytest.raises(ValueError): asyncio.run(m.async_write_verified(out,chunks(),'0'*64,max_bytes=3))
    assert out.getvalue()==b''
