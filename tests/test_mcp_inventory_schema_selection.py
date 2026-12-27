import asyncio,pytest
from pyweb.mcp_client import Tools
def test_contract():
    async def run():
        c=Tools(None,["read"])
        async def inventory(**kw):return [{"name":"read","inputSchema":{"type":"object","properties":{"id":{"type":"integer"}}}}]
        c.verified_inventory=inventory
        assert await c.require_input_fields("read",["id"])=={"id":{"type":"integer"}}
        with pytest.raises(ValueError):await c.require_input_fields("read",["missing"])
        with pytest.raises(PermissionError):await c.require_input_fields("other",["id"])
    asyncio.run(run())
