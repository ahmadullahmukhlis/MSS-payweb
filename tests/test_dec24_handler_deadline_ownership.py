import asyncio
import pytest
from pyweb.http_handler_deadline import (
    HandlerDeadline, HandlerDeadlineExceeded, current_deadline, remaining,
    route_deadlines, run_with_deadline,
)

def test_application_timeout_propagates():
    async def app(scope,receive,send):
        raise TimeoutError("backend unavailable")
    async def send(message):
        pytest.fail("Unexpected synthetic response")
    with pytest.raises(TimeoutError,match="backend unavailable"):
        asyncio.run(HandlerDeadline(app)({"type":"http","method":"GET","path":"/"},None,send))

def test_middleware_deadline_returns_504():
    async def run():
        messages=[]
        async def app(scope,receive,send):
            await asyncio.sleep(1)
        async def send(message):
            messages.append(message)
        await HandlerDeadline(app,default=.001)({"type":"http","method":"GET","path":"/"},None,send)
        assert messages[0]["status"]==504
        assert (b"cache-control",b"no-store") in messages[0]["headers"]
    asyncio.run(run())

def test_started_response_not_replaced():
    async def run():
        messages=[]
        async def app(scope,receive,send):
            await send({"type":"http.response.start","status":200})
            await asyncio.sleep(1)
        async def send(message):
            messages.append(message)
        with pytest.raises(HandlerDeadlineExceeded):
            await HandlerDeadline(app,default=.001)({"type":"http","method":"GET","path":"/"},None,send)
        assert len(messages)==1
    asyncio.run(run())

def test_nested_deadlines_and_scope_restoration():
    async def run():
        async def outer():
            parent=current_deadline()
            async def inner():
                assert current_deadline()<=parent
                assert remaining()>0
            await run_with_deadline(inner(),100)
            assert current_deadline()==parent
        await run_with_deadline(outer(),1)
        assert current_deadline() is None
    asyncio.run(run())

def test_detached_task_cannot_use_expired_scope():
    async def run():
        event=asyncio.Event()
        async def child():
            await event.wait()
            return remaining()
        async def outer():
            return asyncio.create_task(child())
        task=await run_with_deadline(outer(),1)
        event.set()
        with pytest.raises(RuntimeError,match="expired"):
            await task
    asyncio.run(run())

@pytest.mark.parametrize("routes",[[],{("get","/"):1},{("GET","//bad"):1},{("GET","/x?q"):1}])
def test_route_admission(routes):
    with pytest.raises(ValueError):
        route_deadlines(routes)
