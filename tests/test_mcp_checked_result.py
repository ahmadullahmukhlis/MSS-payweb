import asyncio
import pytest
from pyweb.mcp_client import Tools

def test_checked():
    async def run():
        client=Tools(None,["read"])
        async def call(*args,**kwargs): return {"isError":False,"structuredContent":{"ok":True}}
        client.call=call
        assert (await client.call_checked("read",{},require_structured=True))["structuredContent"]["ok"]
        with pytest.raises(ValueError): await client.call_checked("read",{},require_structured=1)
        async def bad(*args,**kwargs): return {"isError":"false"}
        client.call=bad
        with pytest.raises(ValueError): await client.call_checked("read",{})
        async def error(*args,**kwargs): return {"isError":True,"content":"secret"}
        client.call=error
        with pytest.raises(RuntimeError,match="reported failure"): await client.call_checked("read",{})
        async def empty(*args,**kwargs): return {}
        client.call=empty
        with pytest.raises(ValueError): await client.call_checked("read",{},require_structured=True)
    asyncio.run(run())
