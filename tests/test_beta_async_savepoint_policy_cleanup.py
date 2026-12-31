import asyncio
import inspect

import pytest

from pyweb.database_async_session import async_savepoint_authorized


def test_savepoint_rejects_and_closes_nested_policy_coroutine():
    async def exercise():
        async def unfinished():
            return True

        pending = unfinished()

        async def policy(actor):
            return pending

        async def callback(session):
            raise AssertionError("Denied callback executed")

        with pytest.raises(PermissionError, match="Savepoint denied"):
            await async_savepoint_authorized(None, callback, actor=1, authorize=policy)
        assert inspect.getcoroutinestate(pending) == inspect.CORO_CLOSED
    asyncio.run(exercise())
