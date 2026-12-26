import asyncio
import httpx
import pytest
from pyweb.http_retry_policy import RetryPolicy

def run(coro):return asyncio.run(coro)
class Stream(httpx.AsyncByteStream):
    async def __aiter__(self):yield b"x"
def response(code=200):return httpx.Response(code,stream=Stream())

def test_late_response_closed():
    async def main():
        row=response()
        async def send():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return row
        with pytest.raises(TimeoutError):await RetryPolicy().execute_async("GET",send,deadline_seconds=.01)
        assert row.is_closed
    run(main())

def test_late_transport_error():
    async def main():
        calls=[]
        async def send():
            calls.append(1)
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:raise httpx.ReadError("private")
        with pytest.raises(TimeoutError):await RetryPolicy(delay=0).execute_async("GET",send,deadline_seconds=.01,transport_errors=True)
        assert calls==[1]
    run(main())

def test_wait_suppression_no_replay():
    async def main():
        row=response(503);calls=[]
        async def send():calls.append(1);return row
        async def wait(delay):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:pass
        with pytest.raises(TimeoutError):await RetryPolicy(delay=0).execute_async("GET",send,wait=wait,deadline_seconds=.01)
        assert row.is_closed and calls==[1]
    run(main())

def test_observe_return():
    async def main():
        row=response();events=[]
        async def send():return row
        assert await RetryPolicy().execute_async("GET",send,observe=events.append) is row
        assert events==[{"attempt":1,"outcome":"returned","status":200,"delay":None}]
        assert not row.is_closed
        await row.aclose()
    run(main())

def test_observe_retry():
    async def main():
        rows=[response(503),response()];pending=iter(rows);events=[]
        async def send():return next(pending)
        async def observe(event):events.append(event)
        result=await RetryPolicy(delay=0).execute_async("GET",send,observe=observe)
        assert [e["outcome"] for e in events]==["retry-status","returned"] and rows[0].is_closed
        await result.aclose()
    run(main())

def test_transport_observation():
    async def main():
        events=[];calls=[]
        async def send():
            calls.append(1)
            if len(calls)==1:raise httpx.ReadError("private")
            return response()
        result=await RetryPolicy(delay=0).execute_async("GET",send,transport_errors=True,observe=events.append)
        assert events[0]=={"attempt":1,"outcome":"retry-transport","status":None,"delay":0}
        assert "private" not in str(events)
        await result.aclose()
    run(main())

def test_observer_failure_closes_response():
    async def main():
        row=response()
        async def send():return row
        def observe(event):raise ValueError()
        with pytest.raises(ValueError):await RetryPolicy().execute_async("GET",send,observe=observe)
        assert row.is_closed
    run(main())

def test_observer_suppressed_timeout():
    async def main():
        row=response()
        async def send():return row
        async def observe(event):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:pass
        with pytest.raises(TimeoutError):await RetryPolicy().execute_async("GET",send,observe=observe,deadline_seconds=.01)
        assert row.is_closed
    run(main())

def test_invalid_observer_preflight():
    async def send():pytest.fail("unexpected send")
    with pytest.raises(ValueError):run(RetryPolicy().execute_async("GET",send,observe=1))

def test_invalid_wait_result():
    async def main():
        row=response(503)
        async def send():return row
        with pytest.raises(TypeError):await RetryPolicy(delay=0).execute_async("GET",send,wait=lambda v:None)
        assert row.is_closed
    run(main())
