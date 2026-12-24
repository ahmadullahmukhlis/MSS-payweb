import asyncio
from datetime import timedelta
import pytest
from pyweb.scheduler_duration_budget import (
    DurationBudget,duration_execute_async_tasks,duration_execution_require_complete,
)

def test_actual_elapsed_admits_only_fitting_tasks():
    async def run():
        now=[0]
        async def first():
            now[0]+=3
            return "done"
        def second():
            pytest.fail("Estimate exceeds remaining budget")
        result=await duration_execute_async_tasks(DurationBudget(timedelta(seconds=5)),
            {"a":timedelta(seconds=1),"b":timedelta(seconds=3)},
            {"a":first,"b":second},clock=lambda:now[0])
        assert result["results"]=={"a":"done"}
        assert result["deferred"]==("b",)
        assert result["reason"]=="budget"
    asyncio.run(run())

def test_cancellation_and_completion_observer():
    async def run():
        completed=[]
        async def observe(key,value):
            completed.append((key,value))
        async def cancel():
            return bool(completed)
        result=await duration_execute_async_tasks(DurationBudget(timedelta(seconds=5)),
            dict.fromkeys(["a","b"],timedelta(0)),
            {"a":lambda:1,"b":lambda:2},cancelled=cancel,on_completed=observe)
        assert completed==[("a",1)]
        assert result["reason"]=="cancelled"
        assert result["deferred"]==("b",)
    asyncio.run(run())

def test_plan_snapshot_and_complete():
    async def run():
        estimates=dict.fromkeys(["a","b"],timedelta(0))
        def first():
            estimates.clear()
            return 1
        result=await duration_execute_async_tasks(DurationBudget(timedelta(seconds=5)),
            estimates,{"a":first,"b":lambda:2})
        assert duration_execution_require_complete(result)=={"a":1,"b":2}
    asyncio.run(run())

def test_overrun_does_not_undo_admitted_task():
    async def run():
        now=[0]
        async def task():
            now[0]=7
            return "saved"
        result=await duration_execute_async_tasks(DurationBudget(timedelta(seconds=5)),
            {"a":timedelta(seconds=1)},{"a":task},clock=lambda:now[0])
        assert result["results"]=={"a":"saved"}
        assert result["overrun"]==timedelta(seconds=2)
        with pytest.raises(TimeoutError):
            duration_execution_require_complete(result)
    asyncio.run(run())

def test_external_cancellation_propagates():
    async def run():
        started=asyncio.Event()
        async def work():
            started.set()
            await asyncio.sleep(10)
        task=asyncio.create_task(duration_execute_async_tasks(DurationBudget(timedelta(seconds=5)),
            {"a":timedelta(0)},{"a":work}))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())
