import asyncio
import pytest
from pyweb.http_client_async_registry import AsyncHttpClients

def test_shutdown_factory_reentry():
    async def run():
        registry=AsyncHttpClients()
        await registry.register("a", registry.shutdown)
        with pytest.raises(RuntimeError,match="reenter"):
            await asyncio.wait_for(registry.client("a"),1)
        await registry.shutdown()
    asyncio.run(run())
