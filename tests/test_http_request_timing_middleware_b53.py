import pytest
import asyncio
from pyweb.http_request_timing_middleware import RequestTiming
def broken(*args):raise RuntimeError('metrics')
def run(*,clock=lambda:1,observe=None,fail=False,complete=True,scope_type='http'):
    rows=[];messages=[]
    async def app(scope,receive,send):
        await send({'type':'http.response.start','status':200})
        if fail:raise KeyError('app')
        await send({'type':'http.response.body','more_body':not complete})
    async def send(m):messages.append(m)
    asyncio.run(RequestTiming(app,observe=rows.append if observe is None else observe,clock=clock)({'type':scope_type,'method':'GET'},None,send))
    return rows,messages

def test_completed():
    assert run()[0][0]['completed']

def test_status():
    assert run()[0][0]['status']==200

def test_unknown_route():
    assert run()[0][0]['route']=='unknown'

def test_incomplete():
    assert not run(complete=False)[0][0]['completed']

def test_elapsed():
    t=iter([1,2]);assert run(clock=lambda:next(t))[0][0]['elapsed_ms']==1000

def test_bad_clock():
    assert run(clock=broken)[0]==[]

def test_bad_observer():
    assert len(run(observe=broken)[1])==2

def test_app_error():
    with pytest.raises(KeyError):run(fail=True,observe=broken)

def test_non_http():
    assert run(scope_type='websocket')[0]==[]

def test_nonfinite():
    assert run(clock=lambda:float('nan'))[0]==[]
