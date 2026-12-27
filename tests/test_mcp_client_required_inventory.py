import asyncio
import pytest
from pyweb.mcp_client import Tools

def test_verified_inventory():
    async def run():
        client=Tools(None,["a","b"])
        async def inventory(**kwargs):
            return [{"name":"b","inputSchema":{"type":"object"}},{"name":"a","inputSchema":{"type":"object"}}]
        client.inventory=inventory
        assert [x["name"] for x in await client.verified_inventory()]==["a","b"]
        with pytest.raises(PermissionError): await client.verified_inventory(required=["c"])
        with pytest.raises(ValueError): await client.verified_inventory(required=["a","a"])
        async def missing(**kwargs): return []
        client.inventory=missing
        with pytest.raises(LookupError): await client.verified_inventory()
        async def bad(**kwargs): return [{"name":"a"}]
        client.inventory=bad
        with pytest.raises(ValueError): await client.verified_inventory(required=["a"])
    asyncio.run(run())
