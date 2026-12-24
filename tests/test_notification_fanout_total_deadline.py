import asyncio
from itertools import repeat
import pytest
from pyweb.notification_async_fanout import async_fanout,delivery_report,selected_channels

def test_deadline_distinguishes_started_from_unstarted():
    async def run():
        calls=[]
        async def slow(recipient,message):
            calls.append("started")
            try:await asyncio.sleep(10)
            finally:calls.append("closed")
        async def never(recipient,message):
            calls.append("unexpected")
            return True
        result=await async_fanout({"a":slow,"b":never},"user","message",concurrency=1,deadline=.02)
        assert delivery_report(result)["errors"]=={"a":"DeadlineOutcomeUnknown","b":"DeadlineNotStarted"}
        assert calls==["started","closed"]
    asyncio.run(run())

def test_deadline_keeps_completed_channels_and_order():
    async def run():
        async def fast(*args):return True
        async def slow(*args):await asyncio.sleep(10)
        result=await async_fanout({"slow":slow,"fast":fast},"user","message",deadline=.02)
        assert [r.channel for r in result]==["slow","fast"]
        assert result[1].accepted
        assert result[0].error_type=="DeadlineOutcomeUnknown"
    asyncio.run(run())

def test_outer_cancel_cleans_children():
    async def run():
        started=asyncio.Event()
        closed=[]
        async def slow(*args):
            started.set()
            try:await asyncio.sleep(10)
            finally:closed.append(True)
        task=asyncio.create_task(async_fanout({"a":slow},"user","message"))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True]
    asyncio.run(run())

def test_empty_and_invalid_selection():
    async def fast(*args):return True
    assert asyncio.run(async_fanout({"a":fast},"user","message",selected=[]))==()
    with pytest.raises(ValueError):selected_channels({"a":fast},repeat("a"))
    with pytest.raises(ValueError):selected_channels({"a":fast},"a")
    with pytest.raises(ValueError):asyncio.run(async_fanout({"a":fast},"user","message",deadline=True))
