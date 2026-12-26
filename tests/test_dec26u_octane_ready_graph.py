import asyncio
from contextvars import ContextVar
import pytest
from pyweb.octane_task_graph import Task,TaskGraph

async def value(deps):return 1

def run(tasks,**options):return asyncio.run(TaskGraph(tasks).run_ready(**options))

def test_no_layer_barrier():
    async def main():
        finished=asyncio.Event()
        async def slow(d):await finished.wait();return 2
        async def child(d):finished.set();return d["root"]+1
        graph=TaskGraph({"root":Task(value),"slow":Task(slow),"child":Task(child,("root",))},workers=2)
        result=await graph.run_ready(timeout=1)
        assert result.require()=={"root":1,"slow":2,"child":2}
    asyncio.run(main())

def test_target_closure():
    assert run({"a":Task(value),"b":Task(value,("a",)),"c":Task(value)},targets=["b"]).require()=={"a":1,"b":1}

def test_failure_propagation():
    async def fail(d):raise ValueError()
    result=run({"a":Task(fail),"b":Task(value,("a",)),"c":Task(value,("b",)),"d":Task(value)})
    assert set(result.errors)=={"a"} and result.skipped=={"b":("a",),"c":("b",)} and result.results=={"d":1}

def test_worker_budget():
    async def main():
        current=peak=0
        async def task(d):
            nonlocal current,peak
            current+=1;peak=max(peak,current)
            try:await asyncio.sleep(.01);return 1
            finally:current-=1
        result=await TaskGraph({str(i):Task(task) for i in range(8)},workers=2).run_ready()
        assert result.successful and peak==2
    asyncio.run(main())

def test_context_isolated():
    marker=ContextVar("marker",default=0)
    marker.set(5)
    async def get(d):return marker.get()
    assert run({"a":Task(get)}).require()=={"a":0}

def test_dependency_mapping_read_only():
    async def child(d):
        with pytest.raises(TypeError):d["a"]=2
        return d["a"]
    assert run({"a":Task(value),"b":Task(child,("a",))}).require()["b"]==1

def test_deadline():
    async def slow(d):await asyncio.sleep(10)
    result=run({"a":Task(slow),"b":Task(value,("a",))},timeout=.01)
    assert isinstance(result.errors["a"],TimeoutError) and "b" in result.skipped

def test_task_deadline():
    async def slow(d):await asyncio.sleep(10)
    result=run({"a":Task(slow,timeout=.01),"b":Task(value)})
    assert isinstance(result.errors["a"],TimeoutError) and result.results["b"]==1

def test_child_cancellation():
    async def stop(d):raise asyncio.CancelledError()
    result=run({"a":Task(stop),"b":Task(value,("a",))})
    assert isinstance(result.errors["a"],asyncio.CancelledError) and "b" in result.skipped

def test_parent_cancellation_drains():
    async def main():
        started=asyncio.Event();closed=[]
        async def slow(d):
            try:started.set();await asyncio.sleep(10)
            finally:closed.append(True)
        task=asyncio.create_task(TaskGraph({"a":Task(slow)}).run_ready())
        await started.wait();task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True]
    asyncio.run(main())
