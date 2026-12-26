import asyncio
import pytest
from pyweb.scheduler_async_runtime import AsyncScheduler

async def noop():pass

def scheduler():
    clock=[0]
    s=AsyncScheduler(clock=lambda:clock[0])
    s.register("a",10,noop);s.register("b",20,noop)
    return s,clock

def test_pause_many():
    s,_=scheduler()
    assert s.pause_many(["a","b"])==("a","b")
    assert s.paused()==("a","b")

def test_resume_many():
    s,c=scheduler();s.pause_many(["a","b"]);c[0]=5
    assert s.resume_many(["a","b"])==("a","b")
    assert s.next_due("a")==15

def test_unregister_many():
    s,_=scheduler()
    with pytest.raises(KeyError):s.unregister_many(["a","missing"])
    assert s.names()==("a","b")
    assert set(s.unregister_many(["a","b"]))=={"a","b"}

def test_schedule_now():
    s,_=scheduler();s.schedule_many_now(["a","b"])
    assert s.due()==("a","b")

def test_replace_callback():
    s,_=scheduler()
    async def changed():pass
    assert s.replace_callback("a",changed).callback is changed
    assert s.next_due("a")==10

def test_next_wakeup():
    s,_=scheduler();s.pause_many(["a"])
    assert s.next_wakeup()==20

def test_time_until_due():
    s,c=scheduler();c[0]=3
    assert s.time_until_due("a")==7
    s.pause("a");assert s.time_until_due("a") is None

def test_clear_results():
    async def run():
        s,_=scheduler();s.schedule_many_now(["a"]);await s.tick();await s.drain()
        assert s.clear_results(["a"])=={"a":"completed"}
        assert s.results()=={}
    asyncio.run(run())

def test_cancel_many():
    async def run():
        s,_=scheduler()
        async def wait():await asyncio.sleep(60)
        s.replace_callback("a",wait);s.schedule_many_now(["a"]);await s.tick()
        assert await s.cancel_many(["a"])==("a",)
        assert s.results()["a"]=="cancelled"
    asyncio.run(run())

def test_drain_many():
    async def run():
        s,_=scheduler();s.schedule_many_now(["a"]);await s.tick()
        assert await s.drain_many(["a","b"])=={"a":"completed","b":None}
    asyncio.run(run())
