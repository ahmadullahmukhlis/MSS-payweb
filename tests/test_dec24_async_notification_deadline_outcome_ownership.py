import asyncio
import pytest
from pyweb.notification_async_fanout import async_fanout,deliver_one,deliver_required,authorized_async_fanout,async_retry_plan

async def late(*args):
    try:await asyncio.sleep(10)
    except asyncio.CancelledError:return True

def test_suppressed_per_channel_deadline_unknown():
    async def run():
        row=await deliver_one("mail",late,1,{},seconds=.001)
        assert not row.accepted and row.error_type=="DeadlineOutcomeUnknown"
        assert async_retry_plan([row],attempt=1,retry_errors=["DeadlineOutcomeUnknown"])["blocked"]=={"mail":"idempotency_required"}
    asyncio.run(run())

def test_global_deadline_preserves_unknown():
    async def run():
        async def never(*a):pytest.fail("unexpected channel")
        rows=await async_fanout({"a":late,"b":never},1,{},concurrency=1,deadline=.001,seconds=5)
        assert not rows[0].accepted and rows[0].error_type=="DeadlineOutcomeUnknown"
        assert not rows[1].accepted and rows[1].error_type=="DeadlineNotStarted"
    asyncio.run(run())

def test_required_selection_preflight():
    async def run():
        async def forbidden(*a):pytest.fail("unexpected delivery")
        with pytest.raises(ValueError):
            await deliver_required({"a":forbidden,"b":forbidden},1,{},required=["b"],selected=["a"])
    asyncio.run(run())

def test_authorization_precedes_all_deliveries():
    async def run():
        calls=[]
        async def deliver(*a):calls.append("sent");return True
        async def deny(actor,recipient,name):return name=="a"
        channels={"a":deliver,"b":deliver}
        with pytest.raises(PermissionError):
            await authorized_async_fanout(channels,1,{},actor=1,authorize=deny)
        assert calls==[]
        async def permit(*a):return True
        rows=await authorized_async_fanout(channels,1,{},actor=1,authorize=permit,selected=["b"])
        assert [r.channel for r in rows]==["b"] and calls==["sent"]
    asyncio.run(run())
