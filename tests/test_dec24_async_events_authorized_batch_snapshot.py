import asyncio
import pytest
from pyweb.events_async_ordered_dispatch import AsyncEventBus

def test_denial_before_any_listener():
    async def run():
        bus=AsyncEventBus()
        bus.listen("one",lambda p:pytest.fail("listener invoked"))
        with pytest.raises(PermissionError):
            await bus.dispatch_authorized_batch([("one",{}),("two",{})],
                actor=1,authorize=lambda a,n,p:n=="one")
    asyncio.run(run())

def test_policy_and_listener_mutations_do_not_change_plan():
    async def run():
        bus=AsyncEventBus()
        payload={"items":[1]}
        def mutate(p):
            p["items"].append(2)
            return p["items"]
        bus.listen("one",mutate)
        bus.listen("one",lambda p:p["items"])
        bus.listen("two",lambda p:p["items"])
        async def permit(actor,name,p):
            p["items"].append(99)
            payload["items"].append(88)
            bus.clear_listeners("two")
            return True
        result=await bus.dispatch_authorized_batch([("one",payload),("two",payload)],
            actor=1,authorize=permit)
        assert result==({"event":"one","results":[[1,2],[1]]},{"event":"two","results":[[1]]})
    asyncio.run(run())

def test_deadline_suppression_rejected():
    async def run():
        bus=AsyncEventBus()
        async def listener(p):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return "late"
        bus.listen("one",listener)
        with pytest.raises(TimeoutError):await bus.dispatch_timeout("one",seconds=.001)
    asyncio.run(run())

def test_invalid_selection_precedes_policy():
    async def run():
        bus=AsyncEventBus()
        with pytest.raises(ValueError):
            await bus.dispatch_authorized_batch([("ok",{}),([],None)],actor=1,
                authorize=lambda *a:pytest.fail("policy invoked"))
    asyncio.run(run())
