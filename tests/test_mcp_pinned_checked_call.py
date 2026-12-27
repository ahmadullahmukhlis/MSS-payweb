import asyncio
import pytest
from pyweb.mcp_client import Tools

def test_pinned_invocation():
    async def run():
        t=Tools(None,["read"])
        args={"id":1}
        async def verify(expected,*,required):
            assert required==["read"]
            if expected!="a"*64:raise PermissionError("changed")
            args["id"]=2
        async def checked(name,arguments,**kwargs):
            assert kwargs["require_structured"] is True
            return arguments
        t.require_inventory_fingerprint=verify
        t.call_checked=checked
        assert await t.call_pinned("read",args,fingerprint="a"*64,require_structured=True)=={"id":1}
        with pytest.raises(PermissionError):await t.call_pinned("read",args,fingerprint="b"*64)
        with pytest.raises(PermissionError):await t.call_pinned("other",args,fingerprint="a"*64)
        with pytest.raises(ValueError):await t.call_pinned("read",args,fingerprint="a"*64,timeout=True)
    asyncio.run(run())
