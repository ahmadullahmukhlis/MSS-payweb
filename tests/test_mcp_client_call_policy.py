import asyncio,pytest
from pyweb.mcp_client import Tools
def test_authorization():
    async def run():
        c=Tools(None,["read"])
        async def checked(name,args,**kw):return args
        c.call_checked=checked
        async def allow(ctx,name,args):
            args["id"]=2
            return True
        assert await c.call_authorized("read",{"id":1},authorize=allow)=={"id":1}
        with pytest.raises(PermissionError):await c.call_authorized("read",{},authorize=lambda *a:1)
    asyncio.run(run())
