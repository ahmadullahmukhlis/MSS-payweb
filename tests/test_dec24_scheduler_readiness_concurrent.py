import asyncio
import pytest
from pyweb.scheduler_dependency_readiness import async_readiness_bounded,async_readiness_quorum,async_guarded_quorum_task

def test_concurrency_and_order():
    async def run():
        active=peak=0
        async def check():
            nonlocal active,peak
            active+=1
            peak=max(peak,active)
            await asyncio.sleep(.001)
            active-=1
            return True
        rows={str(i):check for i in range(12)}
        report=await async_readiness_bounded(rows,concurrency=3)
        assert report["ready"] and peak==3
        assert list(report["checks"])==list(rows)
    asyncio.run(run())

def test_timeout_and_invalid_boolean_fail_closed():
    async def run():
        async def slow():
            await asyncio.sleep(10)
        report=await async_readiness_bounded({"slow":slow,"bad":lambda:1,"good":lambda:True},seconds=.01)
        assert report["blocked"]==("slow","bad")
        assert report["errors"]=={"slow":"TimeoutError","bad":"TypeError"}
    asyncio.run(run())

def test_required_dependency_overrides_quorum():
    async def run():
        checks={"a":lambda:True,"b":lambda:False,"c":lambda:True}
        assert (await async_readiness_quorum(checks,2))["ready"]
        assert not (await async_readiness_quorum(checks,2,required=["b"]))["ready"]
        seen=[]
        callback=async_guarded_quorum_task(lambda:pytest.fail("executed"),checks,2,required=["b"],on_skip=seen.append)
        await callback()
        assert seen[0]["blocked"]==("b",)
    asyncio.run(run())

def test_external_cancellation_propagates():
    async def run():
        started=asyncio.Event()
        async def check():
            started.set()
            await asyncio.sleep(10)
        task=asyncio.create_task(async_readiness_bounded({"a":check}))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())

def test_invalid_policy_before_checks():
    with pytest.raises(ValueError):
        asyncio.run(async_readiness_bounded({"a":lambda:pytest.fail("executed")},concurrency=True))
