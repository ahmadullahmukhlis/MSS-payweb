import asyncio
from pyweb.scheduler_async_runtime import AsyncScheduler
def test_tick():
    async def run():
        now=[0];calls=[]
        async def task():calls.append(1)
        s=AsyncScheduler(clock=lambda:now[0])
        s.register("a",1,task)
        now[0]=5
        assert await s.tick()==("a",)
        assert await s.tick()==()
        assert await s.drain()=={"a":"completed"}
        assert calls==[1]
        s.unregister("a")
    asyncio.run(run())
