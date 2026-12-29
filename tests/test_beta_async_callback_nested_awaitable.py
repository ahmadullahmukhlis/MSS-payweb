import asyncio
import pytest
from pyweb.database_async_session import async_call


def test_async_call_rejects_unfinished_callback_work():
    async def run():
        async def inner():
            return 1
        async def nested():
            return inner()
        async def lazy():
            yield 1
        async def returns_generator():
            return lazy()
        async def valid():
            return await inner()
        with pytest.raises(TypeError, match="unfinished awaitable"):
            await async_call(nested)
        with pytest.raises(TypeError, match="lazy async generator"):
            await async_call(returns_generator)
        assert await async_call(valid) == 1
    asyncio.run(run())
