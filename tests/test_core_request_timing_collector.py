import asyncio
import pytest
from pyweb.http_response_timing import *

def test_capacity():
    c=RequestTimings(maximum=1);c.add("a",1)
    with pytest.raises(ValueError):c.add("b",2)
def test_duplicate():
    c=RequestTimings();c.add("a",1)
    with pytest.raises(ValueError):c.add("a",2)
def test_snapshot():
    c=RequestTimings();c.add("a",1);c.snapshot()["a"]=9
    assert c.snapshot()=={"a":1}
def test_close():
    c=RequestTimings();c.close()
    with pytest.raises(RuntimeError):c.add("a",1)
def test_scope():
    with request_timing_scope() as c:
        record_timing("a",1);assert c.snapshot()=={"a":1}
    with pytest.raises(RuntimeError):current_timings()
def test_nested():
    with request_timing_scope() as outer:
        with request_timing_scope() as inner:assert inner is not outer
        assert current_timings() is outer
def test_measure():
    with request_timing_scope() as c:
        with measure_timing("db",clock=iter([1,2]).__next__):pass
        assert c.snapshot()=={"db":1000}
def test_async_measure():
    async def run():
        with request_timing_scope() as c:
            async with measure_async_timing("db",clock=iter([1,2]).__next__):pass
            assert c.snapshot()=={"db":1000}
    asyncio.run(run())
def test_middleware():
    async def run():
        rows=[]
        async def app(scope,receive,send):
            record_timing("db",2)
            await send({"type":"http.response.start","headers":[]})
        async def send(m):rows.append(m)
        await RequestTimingCollectorMiddleware(app)({"type":"http"},None,send)
        assert rows[0]["headers"]==[(b"server-timing",b"db;dur=2.000")]
    asyncio.run(run())
def test_install():
    from fastapi import FastAPI
    a=FastAPI();assert install_request_timing_collector(a) is a
