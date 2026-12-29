import asyncio
import pytest
from pyweb.database_async_session import async_call


def test_async_callback_rejects_unfinished_sync_generator_results():
    async def run():
        def values():
            yield 1
        generator=values()
        async def unfinished():
            return generator
        with pytest.raises(TypeError,match="lazy generator"):
            await async_call(unfinished)
        assert generator.gi_frame is None
        async def completed():
            return [1]
        assert await async_call(completed)==[1]
    asyncio.run(run())
