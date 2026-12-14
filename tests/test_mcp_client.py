import asyncio
import sys
import pytest
from pyweb.mcp_client import Tools,local_client

def test_tool_policy_before_calls():
    class Session:
        async def call_tool(self,*a,**k):raise AssertionError("Forbidden call executed")
    async def run():
        with pytest.raises(PermissionError):await Tools(Session(),["read"]).call("write",{})
        with pytest.raises(ValueError):await Tools(Session(),["read"]).call("read",{"x":"a"*65537})
    asyncio.run(run())

def test_stdio_roundtrip(tmp_path):
    pytest.importorskip("mcp")
    script=tmp_path/"server.py"
    script.write_text("from mcp.server.fastmcp import FastMCP\ns=FastMCP('test')\n@s.tool()\ndef add(a:int,b:int)->int:return a+b\ns.run(transport='stdio')\n")
    async def run():
        async with local_client(sys.executable,[str(script)],allowed=["add"]) as client:
            assert [item["name"] for item in await client.inventory()]==["add"]
            result=await client.call("add",{"a":2,"b":3})
            assert not result.get("isError",False)
            assert "5" in str(result["content"])
    asyncio.run(run())
