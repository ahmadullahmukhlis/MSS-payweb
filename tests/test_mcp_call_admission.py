import asyncio
from itertools import repeat
import pytest
from pyweb.mcp_client import Tools

class Result:
    def __init__(self,value):self.value=value
    def model_dump(self,**kwargs):return self.value

def test_admission_concurrency_and_argument_snapshot():
    async def run():
        started=asyncio.Event();release=asyncio.Event();seen=[]
        class Session:
            async def call_tool(self,name,arguments):
                seen.append(arguments)
                started.set()
                await release.wait()
                return Result({"content":[]})
        tools=Tools(Session(),["read"],concurrency=1,max_pending=2)
        first=asyncio.create_task(tools.call("read",{"x":1}))
        await started.wait()
        value={"nested":[2]}
        second=asyncio.create_task(tools.call("read",value))
        await asyncio.sleep(0)
        value["nested"][0]=3
        assert tools.pending==2
        with pytest.raises(OverflowError):await tools.call("read",{})
        release.set()
        await asyncio.gather(first,second)
        assert seen==[{"x":1},{"nested":[2]}]
        assert tools.pending==0
    asyncio.run(run())

def test_deadline_includes_wait_and_releases_admission():
    async def run():
        gate=asyncio.Event()
        started=asyncio.Event()
        class Session:
            async def call_tool(self,name,arguments):
                started.set()
                await gate.wait()
                return Result({"content":[]})
        tools=Tools(Session(),["read"],concurrency=1,max_pending=2)
        first=asyncio.create_task(tools.call("read",{}))
        await started.wait()
        with pytest.raises(TimeoutError):await tools.call("read",{},timeout=.01)
        assert tools.pending==1
        first.cancel()
        with pytest.raises(asyncio.CancelledError):await first
        assert tools.pending==0
        gate.set()
        assert await tools.call("read",{})=={"content":[]}
    asyncio.run(run())

def test_policy_and_strict_payload():
    class Session:
        async def call_tool(self,*a,**kw):return Result({"content":"x"*100})
    async def run():
        tools=Tools(Session(),["read"],max_bytes=32)
        with pytest.raises(PermissionError):await tools.call("write",{})
        for value in ({1:"x"},{"x":(1,2)},{"x":float("nan")}):
            with pytest.raises(ValueError):await tools.call("read",value)
        with pytest.raises(ValueError):await tools.call("read",{})
        assert tools.pending==0
    asyncio.run(run())
    for allowed in ("read",["read","read"],repeat("read")):
        with pytest.raises(ValueError):Tools(None,allowed)
