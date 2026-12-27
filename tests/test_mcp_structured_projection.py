import asyncio,pytest
from pyweb.mcp_client import Tools
def test_projection():
    async def run():
        c=Tools(None,["read"])
        async def checked(*a,**kw):return {"structuredContent":{"id":1,"private":"x"}}
        c.call_checked=checked
        assert await c.call_projected("read",{},["id"])=={"id":1}
        with pytest.raises(ValueError):await c.call_projected("read",{},["missing"])
        with pytest.raises(ValueError):await c.call_projected("read",{},["id","id"])
    asyncio.run(run())
