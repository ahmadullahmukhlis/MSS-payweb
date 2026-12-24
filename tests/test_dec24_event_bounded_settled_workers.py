import asyncio
import pytest
from pyweb.events_async_ordered_dispatch import AsyncEventBus

def test_bounded_workers_and_registration_order():
    async def run():
        bus=AsyncEventBus()
        active=peak=0
        async def listener(value,index):
            nonlocal active,peak
            active+=1
            peak=max(peak,active)
            await asyncio.sleep(.001*(10-index))
            active-=1
            return value+index
        for i in range(10):
            bus.listen("event",lambda value,i=i:listener(value,i))
        result=await bus.dispatch_concurrent_settled("event",10,maximum=3)
        assert peak==3
        assert [r["value"] for r in result]==list(range(10,20))
    asyncio.run(run())

def test_failure_isolated_from_other_listeners():
    async def run():
        bus=AsyncEventBus()
        def fail(value):
            raise ValueError("failure")
        bus.listen_many("event",[fail,lambda v:v+1])
        result=await bus.dispatch_concurrent_settled("event",1)
        assert isinstance(result[0]["error"],ValueError)
        assert result[1]=={"ok":True,"value":2}
    asyncio.run(run())

def test_payload_copies():
    async def run():
        bus=AsyncEventBus()
        def mutate(value):
            value.append(1)
            return value
        bus.listen_many("event",[mutate,mutate])
        payload=[]
        result=await bus.dispatch_concurrent_settled("event",payload,isolate=True)
        assert [r["value"] for r in result]==[[1],[1]]
        assert payload==[]
    asyncio.run(run())

def test_deadline_and_cleanup():
    async def run():
        bus=AsyncEventBus()
        stopped=[]
        async def slow(value):
            try:
                await asyncio.sleep(10)
            finally:
                stopped.append(True)
        bus.listen_many("event",[slow,slow])
        with pytest.raises(TimeoutError):
            await bus.dispatch_concurrent_settled("event",timeout=.001)
        assert stopped==[True,True]
    asyncio.run(run())

def test_cancelled_listener_not_success():
    async def run():
        bus=AsyncEventBus()
        async def stop(value):
            raise asyncio.CancelledError()
        bus.listen("event",stop)
        with pytest.raises(asyncio.CancelledError):
            await bus.dispatch_concurrent_settled("event")
    asyncio.run(run())

def test_empty_and_invalid_policy():
    async def run():
        bus=AsyncEventBus()
        assert await bus.dispatch_concurrent_settled("event")==[]
        with pytest.raises(ValueError):
            await bus.dispatch_concurrent_settled("event",maximum=True)
    asyncio.run(run())
