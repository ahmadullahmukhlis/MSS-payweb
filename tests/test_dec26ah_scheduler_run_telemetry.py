import asyncio
import pytest
from pyweb.scheduler_async_runtime import AsyncScheduler

def run(fn):asyncio.run(fn())
async def done():pass
async def fail():raise ValueError("private")

def test_completed():
    async def main():
        now=[0];s=AsyncScheduler(clock=lambda:now[0])
        s.register("a",1,done);now[0]=4
        await s.tick();await s.drain()
        row=s.history()[0]
        assert row["name"]=="a" and row["outcome"]=="completed" and row["missed_intervals"]==3
        assert row["run_seconds"]>=0 and row["queue_seconds"]>=0
    run(main)

def test_failed():
    async def main():
        s=AsyncScheduler();s.register("a",1,fail);s.schedule_now("a")
        await s.tick();await s.drain()
        row=s.history(outcome="failed")[0]
        assert row["error_type"]=="ValueError" and "private" not in str(row)
    run(main)

def test_queued_and_active():
    async def main():
        entered=asyncio.Event();release=asyncio.Event()
        async def task():entered.set();await release.wait()
        s=AsyncScheduler(concurrency=1);s.register("a",1,task);s.register("b",1,done)
        s.schedule_many_now(["a","b"]);await s.tick();await entered.wait()
        assert s.history_summary()["queued"]==1 and s.history_summary()["executing"]==1
        assert s.active_runs()["a"]["started"] is not None
        release.set();await s.drain()
        assert not s.active_runs()
    run(main)

def test_cancelled_before_start():
    async def main():
        s=AsyncScheduler(concurrency=1);s.register("a",1,done)
        s.schedule_now("a");await s.tick();await s.cancel_many(["a"])
        row=s.history()[0]
        assert row["outcome"]=="cancelled" and row["run_seconds"] is None
    run(main)

def test_retention():
    async def main():
        s=AsyncScheduler(history_limit=2);s.register("a",1,done)
        for _ in range(3):s.schedule_now("a");await s.tick();await s.drain()
        assert [r["id"] for r in s.history()]==[3,2]
        assert s.history_summary()["evicted"]==1
    run(main)

def test_history_copy():
    async def main():
        s=AsyncScheduler();s.register("a",1,done);s.schedule_now("a")
        await s.tick();await s.drain()
        s.history()[0]["name"]="changed"
        assert s.history()[0]["name"]=="a"
    run(main)

def test_filter():
    async def main():
        s=AsyncScheduler();s.register("a",1,done);s.register("b",1,fail)
        s.schedule_many_now(["a","b"]);await s.tick();await s.drain()
        assert len(s.history(names=["a"]))==1
        assert len(s.history(outcome="failed"))==1
        assert [r["id"] for r in s.history(before=2)]==[1]
    run(main)

def test_authorized():
    async def main():
        s=AsyncScheduler();s.register("a",1,done);s.schedule_now("a")
        await s.tick();await s.drain()
        with pytest.raises(PermissionError):await s.authorized_history(actor="u",authorize=lambda a,n:n=="a",names=["a","b"])
        assert len(await s.authorized_history(actor="u",authorize=lambda *a:True,names=["a"]))==1
    run(main)

def test_clear():
    async def main():
        s=AsyncScheduler();s.register("a",1,done);s.schedule_now("a");await s.tick();await s.drain()
        with pytest.raises(PermissionError):s.clear_history()
        assert s.clear_history(confirmed=True)==1 and not s.history()
        assert s.results()=={"a":"completed"}
    run(main)

def test_invalid_limit():
    with pytest.raises(ValueError):AsyncScheduler(history_limit=True)
    s=AsyncScheduler()
    with pytest.raises(ValueError):s.history(limit=0)
    with pytest.raises(ValueError):s.history(names=["a","a"])
