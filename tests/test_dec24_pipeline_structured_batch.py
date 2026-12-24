import asyncio
import pytest
from pyweb.queue_handler_middleware_pipeline import AsyncJobPipeline, async_pipeline_bounded_outcomes

@pytest.mark.parametrize("settled",[True,False])
def test_order_and_worker_count(settled):
    async def run():
        tasks=set()
        active=peak=0
        async def job(value):
            nonlocal active,peak
            tasks.add(asyncio.current_task())
            active+=1
            peak=max(peak,active)
            await asyncio.sleep(.001)
            active-=1
            return value*2
        if settled:
            rows=await async_pipeline_bounded_outcomes(job,range(40),concurrency=3)
            assert [v["result"] for v in rows]==list(range(0,80,2))
        else:
            assert await AsyncJobPipeline(job).batch(range(40),concurrency=3)==tuple(range(0,80,2))
        assert peak==3
        assert len(tasks)==3
    asyncio.run(run())

def test_settled_failures_and_empty():
    async def run():
        def job(value):
            if value==1:
                raise ValueError("bad")
            return None
        rows=await async_pipeline_bounded_outcomes(job,[0,1,2])
        assert rows[1]=={"index":1,"ok":False,"error_type":"ValueError"}
        assert rows[0]["result"] is None
        assert await AsyncJobPipeline(job).batch([])==()
    asyncio.run(run())

def test_external_cancellation_drains_workers():
    async def run():
        active=set()
        entered=asyncio.Event()
        async def job(value):
            active.add(value)
            entered.set()
            try:
                await asyncio.sleep(10)
            finally:
                active.remove(value)
        task=asyncio.create_task(async_pipeline_bounded_outcomes(job,range(10),concurrency=2))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not active
    asyncio.run(run())

def test_cancelled_job_never_reports_success():
    async def run():
        async def job(value):
            raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):
            await async_pipeline_bounded_outcomes(job,[1])
    asyncio.run(run())

def test_budget_preflight():
    async def run():
        with pytest.raises(ValueError):
            await AsyncJobPipeline(lambda _:pytest.fail("Executed")).batch(range(5),maximum=4)
    asyncio.run(run())
