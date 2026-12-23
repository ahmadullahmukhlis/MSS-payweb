
import asyncio
import pytest
from pyweb.advanced import AsyncEvents

def test_async_controls():
    async def scenario():
        events=AsyncEvents()
        async def first(value):
            return value+1
        assert events.listen_many("order.done",[first])==1
        events.prepend_listener("order.done",lambda v:v*2)
        assert events.event_names_under("order.")==("order.done",)
        assert await events.dispatch_required("order.done",3)==[6,4]
        assert await events.dispatch_parallel("order.done",3,concurrency=1)==[6,4]
        assert await events.dispatch_timeout("order.done",3,seconds=2)==[6,4]
        assert await events.dispatch_filtered("order.done",3,predicate=lambda fn:fn is first)==[4]
        async with events.subscribe("order.done",lambda v:False):
            assert not await events.dispatch_until_false("order.done",3)
        assert await events.dispatch_until_false("order.done",3)
        assert events.forget_listener(first)==1
        with pytest.raises(LookupError):
            await events.dispatch_required("missing")
    asyncio.run(scenario())

def test_timeout_cancels_async_listener():
    async def scenario():
        events=AsyncEvents()
        cancelled=[]
        async def slow(value):
            try:
                await asyncio.sleep(10)
            finally:
                cancelled.append(True)
        events.listen("slow",slow)
        with pytest.raises(asyncio.TimeoutError):
            await events.dispatch_timeout("slow",seconds=0.01)
        assert cancelled==[True]
    asyncio.run(scenario())
