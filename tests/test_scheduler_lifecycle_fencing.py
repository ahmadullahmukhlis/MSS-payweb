import asyncio
import pytest
from pyweb.scheduler_async_runtime import AsyncScheduler

def test_single_clock_sample_and_invalid_clock():
    async def run():
        values=iter([0,2,1,float("nan")])
        s=AsyncScheduler(clock=lambda:next(values))
        async def work():pass
        s.register("job",1,work)
        assert await s.tick()==("job",)
        assert (await s.drain())["job"]=="completed"
        with pytest.raises(ValueError):await s.tick()
        with pytest.raises(ValueError):await s.tick()
    asyncio.run(run())

def test_stop_before_task_starts_and_restart():
    async def run():
        clock=[0]
        s=AsyncScheduler(clock=lambda:clock[0])
        calls=[]
        async def work():calls.append(1)
        s.register("job",1,work)
        clock[0]=1
        await s.tick()
        await s.stop()
        assert not s.running() and s.results()["job"]=="cancelled"
        assert calls==[]
        clock[0]=2
        await s.tick()
        assert (await s.drain())["job"]=="completed"
        assert calls==[1]
    asyncio.run(run())

def test_stop_blocks_tick_during_cleanup():
    async def run():
        clock=[0]
        s=AsyncScheduler(clock=lambda:clock[0])
        started=asyncio.Event();cleaning=asyncio.Event();release=asyncio.Event()
        async def work():
            started.set()
            try:await asyncio.sleep(100)
            finally:
                cleaning.set()
                await release.wait()
        s.register("job",1,work)
        clock[0]=1
        await s.tick();await started.wait()
        stopping=asyncio.create_task(s.stop())
        await cleaning.wait()
        clock[0]=2
        assert await s.tick()==()
        release.set();await stopping
        assert not s.running()
    asyncio.run(run())

def test_self_drain_and_cross_loop():
    clock=[0]
    s=AsyncScheduler(clock=lambda:clock[0])
    async def run():
        async def work():
            with pytest.raises(RuntimeError):await s.drain()
            with pytest.raises(RuntimeError):await s.stop()
        s.register("job",1,work)
        clock[0]=1;await s.tick()
        assert (await s.drain())["job"]=="completed"
    asyncio.run(run())
    with pytest.raises(RuntimeError):asyncio.run(s.tick())
