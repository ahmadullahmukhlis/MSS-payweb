import asyncio
import time
import pytest
from pyweb.http_handler_deadline import HandlerDeadline,HandlerDeadlineExceeded,run_with_deadline,current_deadline

def scope(path="/"):
    return {"type":"http","method":"GET","path":path}

def test_blocking_operation_cannot_return_late_success():
    async def work():
        time.sleep(.03)
        return "late"
    with pytest.raises(HandlerDeadlineExceeded):
        asyncio.run(run_with_deadline(work(),.005))

def test_expired_parent_closes_unstarted_coroutine():
    async def run():
        calls=[]
        async def inner():calls.append(1)
        async def outer():
            time.sleep(.03)
            coro=inner()
            with pytest.raises(HandlerDeadlineExceeded):await run_with_deadline(coro,1)
            assert coro.cr_frame is None and not calls
        with pytest.raises(HandlerDeadlineExceeded):await run_with_deadline(outer(),.005)
    asyncio.run(run())

def test_late_response_start_blocked():
    async def run():
        messages=[]
        async def app(s,r,w):
            time.sleep(.03)
            await w({"type":"http.response.start","status":200})
        async def send(m):messages.append(m)
        await HandlerDeadline(app,default=.005)(scope(),None,send)
        assert [m["status"] for m in messages if m["type"]=="http.response.start"]==[504]
    asyncio.run(run())

def test_late_body_after_start_not_forwarded():
    async def run():
        messages=[]
        async def app(s,r,w):
            await w({"type":"http.response.start","status":200})
            time.sleep(.03)
            await w({"type":"http.response.body","body":b"late"})
        async def send(m):messages.append(m)
        with pytest.raises(HandlerDeadlineExceeded):
            await HandlerDeadline(app,default=.005)(scope(),None,send)
        assert len(messages)==1
    asyncio.run(run())

def test_receive_after_deadline_not_invoked():
    async def run():
        calls=[]
        async def receive():calls.append(1)
        async def app(s,r,w):
            time.sleep(.03)
            await r()
        async def send(m):pass
        await HandlerDeadline(app,default=.005)(scope(),receive,send)
        assert calls==[]
    asyncio.run(run())

def test_receive_return_after_deadline_rejected():
    async def run():
        messages=[]
        async def receive():
            time.sleep(.03)
            return {"type":"http.request"}
        async def app(s,r,w):
            await r()
            pytest.fail("late request delivered")
        async def send(m):messages.append(m)
        await HandlerDeadline(app,default=.005)(scope(),receive,send)
        assert messages[0]["status"]==504
    asyncio.run(run())

def test_saved_send_rejected_after_scope():
    async def run():
        saved=[]
        async def app(s,r,w):saved.append(w)
        async def send(m):pytest.fail("expired send")
        await HandlerDeadline(app)(scope(),None,send)
        with pytest.raises(RuntimeError,match="expired"):
            await saved[0]({"type":"http.response.start","status":200})
    asyncio.run(run())

def test_saved_receive_rejected_after_scope():
    async def run():
        saved=[]
        async def app(s,r,w):saved.append(r)
        async def receive():pytest.fail("expired receive")
        await HandlerDeadline(app)(scope(),receive,None)
        with pytest.raises(RuntimeError,match="expired"):await saved[0]()
    asyncio.run(run())

def test_route_inventory_snapshot():
    routes={("GET","/"):1}
    middleware=HandlerDeadline(lambda *a:None,routes=routes)
    routes[("GET","/")]=2
    assert middleware.routes[("GET","/")]==1
    with pytest.raises(TypeError):middleware.routes[("GET","/")]=3

def test_non_http_passthrough():
    async def run():
        async def app(s,r,w):
            assert current_deadline() is None
            assert r is None and w is None
            return 3
        assert await HandlerDeadline(app)({"type":"lifespan"},None,None)==3
    asyncio.run(run())
