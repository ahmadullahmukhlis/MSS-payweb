import asyncio
import pytest
from pyweb.scheduler_callback_isolation import run_async_bounded,execution_report,run_isolated

def test_batch_deadline_reports_started_and_unstarted():
    async def run():
        calls=[]
        async def slow():
            calls.append("started")
            try:await asyncio.sleep(10)
            finally:calls.append("closed")
        async def later():calls.append("unexpected")
        result=await run_async_bounded({"a":slow,"b":later},concurrency=1,deadline=.02)
        assert calls==["started","closed"]
        assert [r.error_type for r in result["outcomes"]]==[
            "BatchDeadlineOutcomeUnknown","BatchDeadlineNotStarted"]
    asyncio.run(run())

def test_individual_deadline_and_callback_error():
    async def run():
        async def slow():await asyncio.sleep(10)
        async def fail():raise ValueError("private")
        async def success():return True
        result=await run_async_bounded({"slow":slow,"error":fail,"ok":success},
                                       concurrency=2,deadline=2,callback_timeout=.02)
        assert execution_report(result)["successful"]==("ok",)
        assert [r.error_type for r in result["outcomes"]]==["CallbackDeadlineExceeded","ValueError",None]
    asyncio.run(run())

def test_outer_cancellation_drains_children():
    async def run():
        started=asyncio.Event()
        closed=[]
        async def callback():
            started.set()
            try:await asyncio.sleep(10)
            finally:closed.append(True)
        task=asyncio.create_task(run_async_bounded({"a":callback}))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True]
    asyncio.run(run())

def test_sync_failure_hook_must_not_be_async():
    def fail():raise ValueError()
    async def hook(*args):pass
    assert run_isolated({"a":fail},on_failure=hook)["hook_failures"]==(
        {"name":"a","error_type":"TypeError"},)

def test_invalid_limits():
    async def callback():pass
    for options in ({"concurrency":True},{"deadline":0},{"callback_timeout":float("inf")}):
        with pytest.raises(ValueError):asyncio.run(run_async_bounded({"a":callback},**options))
