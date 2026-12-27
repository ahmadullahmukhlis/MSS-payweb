import asyncio
import pytest
from pyweb.mcp_client import Tools, local_client

@pytest.mark.parametrize("allowed",[{},None,1])
def test_allowlist(allowed):
    with pytest.raises(ValueError): Tools(None,allowed)

def test_deadline():
    async def run():
        with pytest.raises(ValueError): await Tools(None,["read"],call_timeout=2).call("read",{},timeout=3)
    asyncio.run(run())

def test_executable_type():
    async def run():
        with pytest.raises(ValueError):
            async with local_client(None,[],allowed=["read"]): pass
    asyncio.run(run())
