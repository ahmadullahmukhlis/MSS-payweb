import asyncio
import pytest
from pyweb.database_async_session import async_call,async_savepoint_timeout,async_transaction_timeout


def test_async_timeout_bounds_reject_huge_integers_without_session_access():
    async def run():
        for helper in (async_savepoint_timeout,async_transaction_timeout):
            for seconds in (10**1000, -(10**1000), float("inf"), float("nan"), True, 0):
                with pytest.raises(ValueError,match="Invalid"):
                    await helper(object(),lambda session:None,seconds=seconds)
    asyncio.run(run())


def test_invalid_direct_generators_are_closed():
    async def run():
        def values():
            yield 1
        async def async_values():
            yield 1
        generator=values()
        async_generator=async_values()
        for item in (generator,async_generator):
            with pytest.raises(TypeError,match="Async callback required"):
                await async_call(lambda:item)
        assert generator.gi_frame is None
        assert async_generator.ag_frame is None
    asyncio.run(run())
