import asyncio
import pytest
from pyweb.mail_transport_failover import (
    ConfirmedNotDelivered, AmbiguousMailSubmission, send_async_failover,
    async_failover_sender, public_report, transport_order,
)

def test_confirmed_rejection_allows_ordered_fallback():
    async def run():
        calls=[]
        async def first(message):
            calls.append(("first",message))
            raise ConfirmedNotDelivered()
        async def second(message):
            calls.append(("second",message))
            return "receipt"
        report=await send_async_failover({"a":first,"b":second},"msg")
        assert calls==[("first","msg"),("second","msg")]
        assert report["result"]=="receipt"
        assert public_report(report)=={"submitted":True,"transport":"b","attempts":[
            {"transport":"a","status":"not_delivered"},{"transport":"b","status":"submitted"}]}
    asyncio.run(run())

@pytest.mark.parametrize("error",[RuntimeError,TimeoutError])
def test_ambiguous_failure_never_falls_back(error):
    async def run():
        async def first(message):
            raise error("unknown outcome")
        async def second(message):
            pytest.fail("Duplicate submission risk")
        with pytest.raises(error,match="unknown outcome"):
            await send_async_failover({"a":first,"b":second},None)
    asyncio.run(run())

def test_timeout_never_falls_back():
    async def run():
        async def slow(message):
            await asyncio.sleep(10)
        async def second(message):
            pytest.fail("Duplicate submission risk")
        with pytest.raises(AmbiguousMailSubmission):
            await send_async_failover({"a":slow,"b":second},None,timeout=.001)
    asyncio.run(run())

def test_external_cancellation_propagates():
    async def run():
        started=asyncio.Event()
        async def slow(message):
            started.set()
            await asyncio.sleep(10)
        async def second(message):
            pytest.fail("Duplicate submission risk")
        task=asyncio.create_task(send_async_failover({"a":slow,"b":second},None))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())

def test_sender_snapshots_registry_and_requires_delivery():
    async def reject(message):
        raise ConfirmedNotDelivered()
    registry={"a":reject}
    sender=async_failover_sender(registry)
    registry.clear()
    with pytest.raises(ConfirmedNotDelivered):
        asyncio.run(sender("msg"))

def test_reject_sync_transport():
    with pytest.raises(TypeError):
        asyncio.run(send_async_failover({"a":lambda message:None},None))

def test_bounded_transport_order():
    with pytest.raises(ValueError):
        transport_order({"a":None},iter(["a"]*17))
