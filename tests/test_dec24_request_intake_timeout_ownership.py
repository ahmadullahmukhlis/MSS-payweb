import asyncio
import pytest
from pyweb.http_request_size_limit import RequestSizeLimit,StrictRequestSizeLimit

@pytest.mark.parametrize("middleware",[RequestSizeLimit,StrictRequestSizeLimit])
def test_transport_timeout_propagates(middleware):
    async def receive():
        raise TimeoutError("transport failure")
    async def app(*args):
        pytest.fail("application invoked")
    async def send(message):
        pytest.fail("unexpected response")
    with pytest.raises(TimeoutError,match="transport failure"):
        asyncio.run(middleware(app)({"type":"http","headers":[]},receive,send))

@pytest.mark.parametrize("middleware",[RequestSizeLimit,StrictRequestSizeLimit])
def test_owned_timeout_returns_408(middleware):
    async def run():
        sent=[]
        async def receive():
            await asyncio.sleep(10)
        async def app(*args):
            pytest.fail("application invoked")
        async def send(message):
            sent.append(message)
        await middleware(app,timeout=.001)({"type":"http","headers":[]},receive,send)
        assert sent[0]["status"]==408
        assert dict(sent[0]["headers"])[b"cache-control"]==b"no-store"
    asyncio.run(run())

def test_suppressed_deadline_still_rejects():
    async def run():
        sent=[]
        async def receive():
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                return {"type":"http.request","body":b"late"}
        async def app(*args):
            pytest.fail("late request admitted")
        async def send(message):
            sent.append(message)
        await RequestSizeLimit(app,timeout=.001)({"type":"http","headers":[]},receive,send)
        assert sent[0]["status"]==408
    asyncio.run(run())

def test_external_cancellation_propagates():
    async def run():
        started=asyncio.Event()
        async def receive():
            started.set()
            await asyncio.sleep(10)
        async def app(*args):
            pytest.fail("application invoked")
        async def send(message):
            pytest.fail("response emitted")
        task=asyncio.create_task(RequestSizeLimit(app)({"type":"http","headers":[]},receive,send))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())
