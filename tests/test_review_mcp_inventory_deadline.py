import asyncio
import pytest
from pyweb.mcp_client import Tools

def test_inventory_timeout_ceiling():
    async def run():
        tools=Tools(None,["read"],call_timeout=2)
        with pytest.raises(ValueError):await tools.inventory(timeout=3)
    asyncio.run(run())
