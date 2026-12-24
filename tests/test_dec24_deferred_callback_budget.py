import asyncio
import pytest
from pyweb.http_deferred_callbacks import DeferredQueue, DeferredMiddleware, defer

def test_total_budget_skips_later_work():
    async def run():
        queue=DeferredQueue()
        async def slow():
            await asyncio.sleep(1)
        async def later():
            pytest.fail("Budget exceeded")
        queue.add("slow",slow)
        queue.add("later",later)
        result=await queue.run(total_timeout=.001)
        assert [(r.name,r.status) for r in result]==[("slow","timeout"),("later","skipped")]
        assert queue.pending()==()
    asyncio.run(run())

def test_callback_timeout_is_not_timer_expiry():
    async def run():
        queue=DeferredQueue()
        async def callback():
            raise TimeoutError("storage failed")
        queue.add("work",callback)
        assert (await queue.run())[0].status=="failed"
    asyncio.run(run())

def test_per_callback_timeout_does_not_cancel_remaining():
    async def run():
        queue=DeferredQueue()
        async def slow():
            await asyncio.sleep(1)
        async def fast():
            pass
        queue.add("slow",slow,timeout=.001)
        queue.add("fast",fast)
        assert [r.status for r in await queue.run(total_timeout=1)]==["timeout","completed"]
    asyncio.run(run())

def test_external_cancellation_propagates():
    async def run():
        queue=DeferredQueue()
        started=asyncio.Event()
        async def callback():
            started.set()
            await asyncio.sleep(1)
        queue.add("first",callback)
        task=asyncio.create_task(queue.run())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        with pytest.raises(RuntimeError):
            queue.add("second",callback)
    asyncio.run(run())

def test_observer_error_does_not_break_sent_response():
    async def run():
        messages=[]
        async def app(scope,receive,send):
            async def callback():
                pass
            defer("work",callback)
            await send({"type":"http.response.start","status":200})
            await send({"type":"http.response.body","body":b"ok"})
        async def send(message):
            messages.append(message)
        def observer(results):
            raise RuntimeError("metrics unavailable")
        await DeferredMiddleware(app,observe=observer,total_timeout=1)({"type":"http"},None,send)
        assert messages[-1]["body"]==b"ok"
    asyncio.run(run())

def test_invalid_budget_leaves_queue_open():
    async def run():
        queue=DeferredQueue()
        with pytest.raises(ValueError):
            await queue.run(total_timeout=0)
        async def callback():
            pass
        queue.add("work",callback)
        assert (await queue.run())[0].status=="completed"
    asyncio.run(run())
