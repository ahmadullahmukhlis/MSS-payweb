import asyncio
import pytest
from pyweb import http_deferred_callbacks as m

def test_order():
    async def run():
        calls=[]
        async def callback():calls.append("callback")
        async def app(scope,receive,send):
            m.defer("one",callback)
            await send({"type":"http.response.start","status":200,"headers":[]})
            await send({"type":"http.response.body","body":b"ok"})
        async def send(message):calls.append(message["type"])
        await m.DeferredMiddleware(app)({"type":"http"},None,send)
        assert calls==["http.response.start","http.response.body","callback"]
        with pytest.raises(RuntimeError):m.current_deferred()
    asyncio.run(run())

def test_failed_response():
    async def run():
        calls=[]
        async def callback():calls.append("callback")
        async def app(scope,receive,send):
            m.defer("one",callback)
            await send({"type":"http.response.start","status":500,"headers":[]})
            await send({"type":"http.response.body","body":b"error"})
        async def send(message):pass
        await m.DeferredMiddleware(app)({"type":"http"},None,send)
        assert calls==[]
    asyncio.run(run())

def test_timeout_and_cancel():
    async def run():
        queue=m.DeferredQueue()
        async def slow():await asyncio.sleep(1)
        queue.add("cancel",slow)
        assert queue.cancel("cancel")
        queue.add("slow",slow,timeout=.001)
        assert (await queue.run())[0].status=="timeout"
    asyncio.run(run())
