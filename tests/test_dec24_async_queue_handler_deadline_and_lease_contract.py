import asyncio
from types import SimpleNamespace
import pytest
from pyweb.queue_async_handler_bridge import invoke_async,invoke_with_lease,leased_async_handler

def test_suppressed_handler_timeout():
    async def run():
        async def handler():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return "late"
        with pytest.raises(TimeoutError):await invoke_async(handler,timeout=.001)
    asyncio.run(run())

def test_normal_return_and_handler_timeout_error():
    async def run():
        async def handler(x):return x
        assert await invoke_async(handler,7)==7
        async def error():raise TimeoutError("transport")
        with pytest.raises(TimeoutError,match="transport"):await invoke_async(error)
    asyncio.run(run())

def test_invalid_lease_preflight():
    async def run():
        async def handler(*args):pytest.fail("handler invoked")
        with pytest.raises(ValueError):
            await invoke_with_lease(handler,{},SimpleNamespace(heartbeat=lambda:True),timeout=1,interval=0)
        with pytest.raises(TypeError):
            await invoke_with_lease(handler,{},None,timeout=1,interval=1)
    asyncio.run(run())

def test_combined_deadline_validated_at_registration():
    async def handler(payload,context):return payload
    with pytest.raises(ValueError):
        leased_async_handler(handler,timeout=86400,interval=1,lease_seconds=10)
    wrapper=leased_async_handler(handler,timeout=1,interval=.01,lease_seconds=10)
    assert wrapper("value",SimpleNamespace(heartbeat=lambda:True))=="value"
