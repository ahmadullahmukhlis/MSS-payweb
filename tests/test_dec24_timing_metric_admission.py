import asyncio
from itertools import repeat
import pytest
from pyweb.http_response_timing import ResponseTimingMiddleware,timing_summary

def run(clock,**options):
    async def execute():
        sent=[]
        async def app(scope,receive,send):
            await send({"type":"http.response.start","status":200,"headers":[(b"server-timing",b"db;dur=2")]})
            await send({"type":"http.response.body","body":b"ok"})
        async def send(message):
            sent.append(message)
        await ResponseTimingMiddleware(app,clock=clock,**options)({"type":"http"},None,send)
        return sent
    return asyncio.run(execute())

def test_custom_metric_and_existing_header():
    ticks=iter([1,1.125])
    result=run(lambda:next(ticks),name="handler")
    assert result[0]["headers"]==[(b"server-timing",b"db;dur=2"),(b"server-timing",b"handler;dur=125.000")]

@pytest.mark.parametrize("ticks",[[2,1],[float("nan"),1],[1,float("inf")],[0,1e20]])
def test_invalid_clock_does_not_break_response(ticks):
    values=iter(ticks)
    result=run(lambda:next(values))
    assert result[0]["headers"]==[(b"server-timing",b"db;dur=2")]
    assert result[-1]["body"]==b"ok"

def test_disabled_timing_skips_clock():
    def clock():
        pytest.fail("Disabled instrumentation")
    assert len(run(clock,enabled=False)[0]["headers"])==1

def test_clock_exception_does_not_break_response():
    def clock():
        raise RuntimeError("clock")
    assert len(run(clock)[0]["headers"])==1

def test_bounded_summary_consumption():
    with pytest.raises(ValueError):
        timing_summary(repeat(("a",1)))

def test_invalid_metric_name():
    with pytest.raises(ValueError):
        ResponseTimingMiddleware(lambda:None,name="bad name")
