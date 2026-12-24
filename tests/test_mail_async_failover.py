import asyncio
from itertools import repeat
import pytest
from pyweb.mail_transport_failover import (
    ConfirmedNotDelivered,send_failover_async,async_failover_sender,
    public_report,require_submission,transport_order)


def test_order_and_report():
    async def run():
        calls=[]
        async def rejected(message):
            calls.append(("a",message))
            raise ConfirmedNotDelivered()
        async def accepted(message):
            calls.append(("b",message))
            return 42
        report=await send_failover_async({"b":accepted,"a":rejected},"mail",order=["a","b"])
        assert calls==[("a","mail"),("b","mail")]
        assert require_submission(report)==42
        assert public_report(report)=={"submitted":True,"transport":"b",
            "attempts":[{"transport":"a","status":"not_delivered"},{"transport":"b","status":"submitted"}]}
    asyncio.run(run())


def test_ambiguous_timeout_does_not_fail_over():
    async def run():
        calls=[]
        async def slow(message):
            try:await asyncio.sleep(10)
            finally:calls.append("closed")
        async def other(message):calls.append("other")
        with pytest.raises(TimeoutError):
            await send_failover_async({"a":slow,"b":other},"mail",timeout=.01)
        assert calls==["closed"]
    asyncio.run(run())


def test_factory_and_all_rejected():
    async def run():
        async def reject(message):raise ConfirmedNotDelivered()
        sender=async_failover_sender({"a":reject})
        with pytest.raises(ConfirmedNotDelivered):await sender("mail")
        async def accepted(message):return message
        registry={"a":accepted}
        sender=async_failover_sender(registry)
        registry["a"]=reject
        assert await sender("mail")=="mail"
    asyncio.run(run())


def test_nonawaitable_and_invalid_configuration():
    with pytest.raises(TypeError):
        asyncio.run(send_failover_async({"a":lambda m:True},"mail"))
    with pytest.raises(ValueError):transport_order({"a":lambda m:True},repeat("a"))
    with pytest.raises(ValueError):transport_order({"a":lambda m:True},"a")
    with pytest.raises(ValueError):async_failover_sender({"a":lambda m:True},timeout=True)
