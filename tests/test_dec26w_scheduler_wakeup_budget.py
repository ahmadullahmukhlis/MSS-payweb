import asyncio
import pytest
from pyweb.scheduler_async_runtime import AsyncScheduler,periodic_task

async def noop():pass
def run(coro):return asyncio.run(coro)

def test_pending_budget():
    async def check():
        clock=[0];scheduler=AsyncScheduler(clock=lambda:clock[0],concurrency=1,max_pending=2)
        for n in ("a","b","c"):scheduler.register(n,1,noop)
        clock[0]=1
        assert await scheduler.tick()==("a","b")
        assert scheduler.pending_capacity()=={"maximum":2,"running":2,"available":0}
        assert scheduler.next_due("c")==1
        assert await scheduler.tick()==()
        await scheduler.drain()
        assert await scheduler.tick()==("c",)
        await scheduler.drain()
    run(check())

def test_oldest_due_first():
    async def check():
        clock=[0];s=AsyncScheduler(clock=lambda:clock[0],concurrency=1,max_pending=1)
        s.register("later",2,noop);s.register("earlier",1,noop)
        clock[0]=3
        assert await s.tick()==("earlier",)
        await s.drain()
        assert await s.tick()==("later",)
        await s.drain()
    run(check())

def test_wakeup_delay():
    async def check():
        s=AsyncScheduler(clock=lambda:0)
        assert s.wakeup_delay(maximum=10)==10
        s.register("a",2,noop)
        assert s.wakeup_delay(maximum=10)==2
        s.pause("a")
        assert s.wakeup_delay(maximum=10)==10
    run(check())

def test_registration_wakes_server():
    async def check():
        s=AsyncScheduler();stop=asyncio.Event();done=asyncio.Event()
        async def callback():done.set()
        serving=asyncio.create_task(s.serve(stop,poll=30))
        try:
            await asyncio.sleep(0)
            s.register("a",.01,callback)
            await asyncio.wait_for(done.wait(),1)
        finally:
            stop.set();await serving
    run(check())

def test_schedule_now_wakes_server():
    async def check():
        s=AsyncScheduler();stop=asyncio.Event();done=asyncio.Event()
        async def callback():done.set()
        s.register("a",100,callback)
        serving=asyncio.create_task(s.serve(stop,poll=30))
        try:
            await asyncio.sleep(0);s.schedule_now("a")
            await asyncio.wait_for(done.wait(),1)
        finally:stop.set();await serving
    run(check())

def test_resume_wakes_server():
    async def check():
        s=AsyncScheduler();stop=asyncio.Event();done=asyncio.Event()
        async def callback():done.set()
        s.register("a",.01,callback);s.pause("a")
        serving=asyncio.create_task(s.serve(stop,poll=30))
        try:
            await asyncio.sleep(0);s.resume("a")
            await asyncio.wait_for(done.wait(),1)
        finally:stop.set();await serving
    run(check())

def test_capacity_completion_wakes_server():
    async def check():
        s=AsyncScheduler(concurrency=1,max_pending=1);stop=asyncio.Event();done=asyncio.Event()
        async def last():done.set()
        s.register_many([periodic_task("a",100,noop),periodic_task("b",100,last)])
        s.schedule_many_now(["a","b"])
        serving=asyncio.create_task(s.serve(stop,poll=30))
        try:await asyncio.wait_for(done.wait(),1)
        finally:stop.set();await serving
    run(check())

def test_stop_drains_running_task():
    async def check():
        s=AsyncScheduler();stop=asyncio.Event();started=asyncio.Event();closed=[]
        async def task():
            try:started.set();await asyncio.sleep(10)
            finally:closed.append(True)
        s.register("a",100,task);s.schedule_now("a")
        serving=asyncio.create_task(s.serve(stop,poll=30))
        await asyncio.wait_for(started.wait(),1);stop.set()
        await asyncio.wait_for(serving,1)
        assert closed==[True] and not s.running()
    run(check())

def test_cancel_server_cleanup():
    async def check():
        s=AsyncScheduler();stop=asyncio.Event()
        serving=asyncio.create_task(s.serve(stop,poll=30))
        await asyncio.sleep(0)
        serving.cancel()
        with pytest.raises(asyncio.CancelledError):await serving
        assert not s._serving
    run(check())

def test_invalid_budget():
    with pytest.raises(ValueError):AsyncScheduler(concurrency=2,max_pending=1)
    with pytest.raises(ValueError):AsyncScheduler().wakeup_delay(maximum=0)
