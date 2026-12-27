import asyncio
import pytest
from pyweb.mcp_client import Tools

def test_fingerprint():
    async def run():
        client=Tools(None,["read"])
        async def inventory(**kwargs):return [{"name":"read","inputSchema":{"type":"object"}}]
        client.verified_inventory=inventory
        digest=await client.inventory_fingerprint()
        assert await client.require_inventory_fingerprint(digest)==digest
        with pytest.raises(ValueError):await client.require_inventory_fingerprint("bad")
        with pytest.raises(PermissionError):await client.require_inventory_fingerprint("0"*64)
    asyncio.run(run())
