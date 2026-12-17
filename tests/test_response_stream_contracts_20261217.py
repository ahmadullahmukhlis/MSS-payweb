import pytest
from pyweb import http_response_stream_budget as m
import asyncio
async def source():
    yield b"a"
    yield b"bc"

def test_validate_budget():
    with pytest.raises(ValueError):
        m.validate_budget(True)

def test_remaining_bytes():
    assert m.remaining_bytes(3,5)==2

def test_collect_chunks():
    assert m.collect_chunks([b"a",b"bc"],max_bytes=3)==b"abc"

def test_collect_async_chunks():
    assert asyncio.run(m.collect_async_chunks(source(),max_bytes=3))==b"abc"

def test_stream_manifest():
    assert m.stream_manifest([b"a",b"b"],max_bytes=2)["chunks"]==2

def test_require_length():
    with pytest.raises(ValueError):
        list(m.require_length([b"a"],expected=2,max_bytes=2))

def test_split_chunks():
    assert list(m.split_chunks([b"abc"],chunk_size=2,max_bytes=3))==[b"ab",b"c"]

def test_bounded_chunk_count():
    with pytest.raises(ValueError):
        list(m.bounded_chunk_count([b"",b""],max_bytes=0,max_chunks=1))

def test_observed_chunks():
    seen=[];assert list(m.observed_chunks([b"a",b"bc"],seen.append,max_bytes=3))==[b"a",b"bc"] and seen==[1,3]

def test_async_stream_manifest():
    assert asyncio.run(m.async_stream_manifest(source(),max_bytes=3))["bytes"]==3
