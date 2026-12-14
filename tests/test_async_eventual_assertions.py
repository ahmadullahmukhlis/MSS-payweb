import asyncio

import pytest

from pyweb.testing_eventual_assertions import eventually_async


def test_async_eventually_retries_assertions_only():
    async def run():
        calls = []
        async def assertion():
            calls.append(1)
            assert len(calls) >= 3
            return 'ready'
        assert await eventually_async(assertion, timeout=1, interval=.001) == 'ready'
        assert len(calls) == 3
        async def broken():
            raise RuntimeError('not ready')
        with pytest.raises(RuntimeError, match='not ready'):
            await eventually_async(broken)
    asyncio.run(run())


def test_async_eventually_deadline_and_last_assertion():
    async def run():
        async def fails():
            raise AssertionError('still missing')
        with pytest.raises(AssertionError, match='still missing'):
            await eventually_async(fails, timeout=.02, interval=.005)
        async def hangs():
            await asyncio.sleep(10)
        with pytest.raises(TimeoutError):
            await eventually_async(hangs, timeout=.02)
    asyncio.run(run())


def test_async_eventually_cancellation_and_configuration():
    async def run():
        async def hangs():
            await asyncio.sleep(10)
        task = asyncio.create_task(eventually_async(hangs))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        for timeout in (0, -1, float('inf'), True):
            with pytest.raises(ValueError):
                await eventually_async(hangs, timeout=timeout)
    asyncio.run(run())
