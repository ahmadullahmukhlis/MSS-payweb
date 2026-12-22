from pyweb import broadcast_sse_stream as m
import asyncio,pytest
from types import SimpleNamespace
def run(v):return asyncio.run(v)
rows=[{'id':1,'payload':{'x':1}},{'id':2,'payload':{'x':2}}]

def test_stream_byte_policy():
    assert m.stream_byte_policy()['max_bytes']==1048576

def test_stream_page_budget():
    assert m.stream_page_budget(rows,0,m.stream_byte_policy(max_events=1))['cursor']==1

def test_stream_budget_remaining():
    assert m.stream_budget_remaining(m.stream_byte_policy(),used_bytes=1,used_events=1)['events']==999

def test_stream_budget_exhausted():
    assert m.stream_budget_exhausted(m.stream_byte_policy(max_events=1),used_bytes=1,used_events=1)

def test_stream_cursor_header():
    assert m.stream_cursor_header(3)=={'Last-Event-ID':'3'}

def test_stream_checkpoint():
    assert m.stream_checkpoint(1,m.stream_byte_policy())['cursor']==1

def test_stream_checkpoint_restore():
    assert m.stream_checkpoint_restore(m.stream_checkpoint(1,m.stream_byte_policy()))['cursor']==1

def test_stream_checkpoint_page():
    assert m.stream_checkpoint_page(m.stream_checkpoint(0,m.stream_byte_policy()),rows)[1]['cursor']==2

def test_stream_budgeted_frames():
    assert run(_frames())==1

def test_stream_budgeted_response():
    assert m.stream_budgeted_response(None,None,None,'a',None,checkpoint=m.stream_checkpoint(0,m.stream_byte_policy())).media_type=='text/event-stream'

async def _frames():
    async def disconnected():return False
    bus=SimpleNamespace(poll=lambda *v:rows);request=SimpleNamespace(is_disconnected=disconnected)
    return len([v async for v in m.stream_budgeted_frames(bus,request,1,'a',lambda *v:True,checkpoint=m.stream_checkpoint(0,m.stream_byte_policy(max_events=1)),max_polls=1)])
