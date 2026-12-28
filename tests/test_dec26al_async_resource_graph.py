import asyncio
from contextlib import asynccontextmanager,contextmanager
from graphlib import CycleError
import pytest
from pyweb.container_async_resource_graph import AsyncResourceGraph,ResourceSpec

def run(coro):return asyncio.run(coro)
def graph(events):
    @contextmanager
    def root(deps):
        events.append("open-root")
        try:yield 2
        finally:events.append("close-root")
    @asynccontextmanager
    async def leaf(deps):
        events.append("open-leaf")
        try:yield deps["root"]*3
        finally:events.append("close-leaf")
    return AsyncResourceGraph({"leaf":ResourceSpec(leaf,("root",),int),"root":ResourceSpec(root,expected=int)})

def test_order_and_values():
    async def main():
        events=[];g=graph(events)
        assert await g.call(["leaf"],lambda v:v["leaf"])==6
        assert events==["open-root","open-leaf","close-leaf","close-root"]
    run(main())

def test_inventory():
    g=graph([])
    assert g.order(["leaf"])==("root","leaf")
    assert g.dependents("root")==("leaf",)
    assert g.subset(["root"]).names()==("root",)
    assert g.catalog()["leaf"]=={"dependencies":("root",),"typed":True}

def test_cycles():
    with pytest.raises(CycleError):AsyncResourceGraph({"a":ResourceSpec(lambda d:None,("b",)),"b":ResourceSpec(lambda d:None,("a",))})

def test_type_failure_cleanup():
    async def main():
        events=[]
        @contextmanager
        def value(deps):
            try:yield "wrong"
            finally:events.append("closed")
        g=AsyncResourceGraph({"a":ResourceSpec(value,expected=int)})
        with pytest.raises(TypeError):await g.call(["a"],lambda v:None)
        assert events==["closed"]
    run(main())

def test_policy_all_dependencies():
    async def main():
        events=[];g=graph(events)
        with pytest.raises(PermissionError):await g.call_authorized(["leaf"],lambda v:None,actor="u",authorize=lambda a,n:n=="leaf")
        assert not events
    run(main())

def test_policy_async():
    async def main():
        seen=[];g=graph([])
        async def allow(a,n):seen.append(n);return True
        assert await g.call_authorized(["leaf"],lambda v:v["leaf"],actor="u",authorize=allow)==6
        assert seen==["root","leaf"]
    run(main())

def test_body_failure_cleanup():
    async def main():
        events=[];g=graph(events)
        with pytest.raises(ValueError):
            async with g.scope(["leaf"]):raise ValueError("private")
        assert events[-2:]==["close-leaf","close-root"]
    run(main())

def test_swallowed_deadline():
    async def main():
        events=[];g=graph(events)
        async def work(v):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return 1
        with pytest.raises(TimeoutError):await g.call(["leaf"],work,seconds=.01)
        assert events[-2:]==["close-leaf","close-root"]
    run(main())

def test_dependency_values_read_only():
    async def main():
        g=graph([])
        async with g.scope(["leaf"]) as values:
            with pytest.raises(TypeError):values["leaf"]=1
    run(main())

def test_no_suppression():
    async def main():
        @contextmanager
        def suppress(deps):
            try:yield 1
            except ValueError:pass
        g=AsyncResourceGraph({"a":ResourceSpec(suppress)})
        with pytest.raises(ValueError):
            async with g.scope(["a"]):raise ValueError()
    run(main())
