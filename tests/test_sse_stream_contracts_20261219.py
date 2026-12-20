import pytest
from pyweb import broadcast_sse_stream as m
import asyncio
from types import SimpleNamespace

def test_validate_stream_settings():
    with pytest.raises(ValueError):m.validate_bounded_stream_settings(1,1,True,100)

def test_parse_cursor():
    with pytest.raises(ValueError):m.parse_cursor("-1")

def test_event_frame():
    assert m.event_frame(1,{"a":"\n"}).count(b"\n")==3

def test_heartbeat_frame():
    assert m.heartbeat_bytes()==b": heartbeat\n\n"

def test_prepare_frames():
    with pytest.raises(ValueError):m.prepare_frames([{"id":1,"payload":{} }],1)

def test_stream_headers():
    assert m.bounded_stream_headers()["Cache-Control"]=="no-store"

def test_checked_stream():
    async def disconnected():return False
    async def run():
        bus=SimpleNamespace(poll=lambda *a:[{"id":1,"payload":{}}])
        return [f async for f in m.bounded_stream_frames(bus,SimpleNamespace(is_disconnected=disconnected),1,"a",lambda *a:True,max_events=1)]
    assert len(asyncio.run(run()))==1

def test_stream_response():
    assert m.stream_response(iter([b"x"])).headers["cache-control"]=="no-store"

def test_request_cursor():
    from starlette.requests import Request
    r=Request({"type":"http","headers":[(b"last-event-id",b"12")]})
    assert m.request_cursor(r)==12

def test_strict_sse_router():
    assert len(m.bounded_sse_router(None,lambda:1,lambda *a:True).routes)==1
