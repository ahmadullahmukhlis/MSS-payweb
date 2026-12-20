import pytest
from pyweb import broadcast_sse_stream as m
import asyncio
def row(i=1):return {"id":i,"payload":{"x":i}}
class Bus:
    def poll(self,c,a,l):return [row(a+1)]

def test_parse_cursor():
    with pytest.raises(ValueError):m.parse_cursor("١")

def test_validate_stream_settings():
    with pytest.raises(ValueError):m.validate_stream_settings(1,True,10)

def test_encode_event():
    assert m.encode_event(row())=='id: 1\ndata: {"x":1}\n\n'

def test_heartbeat_frame():
    assert m.heartbeat_frame()==": heartbeat\n\n"

def test_validate_poll_rows():
    with pytest.raises(ValueError):m.validate_poll_rows([row(),row()],0)

def test_poll_frames():
    assert m.poll_frames([row(2)],1)["cursor"]==2

def test_stream_headers():
    assert m.stream_headers()["Cache-Control"]=="no-store"

def test_authorized_frames():
    async def collect():return [x async for x in m.authorized_frames(Bus(),"u","a",lambda u,c:False,max_polls=1)]
    assert asyncio.run(collect())==[]

def test_checked_stream():
    assert m.checked_stream(Bus(),"u","a",lambda u,c:True).media_type=="text/event-stream"

def test_strict_sse_router():
    router=m.strict_sse_router(Bus(),lambda:"u",lambda u,c:True);assert router.routes[0].path=="/broadcast-stream/{channel}"
