import asyncio,pytest
from pyweb.broadcast_sse_stream import *
async def frames():
    yield b"ab"
    yield b"cd"
async def collect(rows):return [r async for r in rows]
def test_retry():assert sse_retry_frame(1000)==b"retry: 1000\n\n"
def test_named():assert sse_named_frame(1,"a",{}).startswith(b"event: a\n")
def test_inventory():assert sse_frame_inventory([{"id":1,"event":"a","payload":{}}],0)[0][0]==1
def test_budget():
    with pytest.raises(ValueError):sse_byte_budget(0)
def test_bounded():assert asyncio.run(collect(sse_bounded_bytes(frames(),maximum=3)))==[b"ab"]
def test_observe():
    result=[];asyncio.run(collect(sse_observed_frames(frames(),result.append)));assert result==[{"frames":2,"bytes":4}]
def test_response():assert sse_budget_response(frames(),maximum=4).headers["cache-control"]=="no-store"
def test_cursor():assert sse_cursor_headers(1)=={"Last-Event-ID":"1"}
def test_report():assert sse_stream_report([b"a"])=={"frames":1,"bytes":1}
def test_router():assert len(sse_budget_router(None,lambda:1,lambda *_:True).routes)==1
