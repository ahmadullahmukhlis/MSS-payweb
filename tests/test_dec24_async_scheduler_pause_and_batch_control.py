import asyncio
import pytest
from pyweb.scheduler_async_runtime import AsyncScheduler,periodic_task

def test_pause_resume_and_schedule_now():
    async def run():
        clock=[0]
        seen=[]
        async def work():seen.append("ran")
        s=AsyncScheduler(clock=lambda:clock[0])
        s.register("job",10,work)
        assert s.names()==("job",)
        s.pause("job")
        clock[0]=20
        assert s.paused()==("job",) and s.is_paused("job")
        assert await s.tick()==()
        assert s.resume("job")
        assert s.next_due("job")==30
        assert not s.resume("job")
        s.schedule_now("job")
        assert await s.tick()==("job",)
        await s.drain()
        assert seen==["ran"]
        assert s.catalog()["job"]["last_result"]=="completed"
        assert s.next_due("job")==30
    asyncio.run(run())

def test_batch_registration_preflight_and_reschedule():
    async def work():pass
    s=AsyncScheduler(clock=lambda:100)
    s.register("old",10,work)
    with pytest.raises(ValueError):
        s.register_many([periodic_task("new",1,work),periodic_task("old",1,work)])
    assert s.names()==("old",)
    assert s.register_many([periodic_task("a",2,work),periodic_task("b",3,work)])==("a","b")
    assert s.next_due("a")==102
    s.pause("a")
    s.reschedule("a",5,timeout=7)
    assert s.is_paused("a") and s.next_due("a")==105
    assert s.catalog()["a"]["timeout"]==7
    s.unregister("a")
    assert s.paused()==()

def test_running_task_cannot_be_reconfigured():
    async def run():
        started=asyncio.Event()
        async def work():
            started.set()
            await asyncio.sleep(10)
        s=AsyncScheduler(clock=lambda:0)
        s.register("job",1,work)
        s.schedule_now("job")
        await s.tick()
        await started.wait()
        for operation in (lambda:s.pause("job"),lambda:s.reschedule("job",2),lambda:s.schedule_now("job")):
            with pytest.raises(RuntimeError):operation()
        await s.stop()
    asyncio.run(run())

def test_suppressed_deadline_reports_failure():
    async def run():
        async def work():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return
        s=AsyncScheduler(clock=lambda:0)
        s.register("job",1,work,timeout=.001)
        s.schedule_now("job")
        await s.tick()
        assert (await s.drain())["job"]=="TimeoutError"
    asyncio.run(run())
