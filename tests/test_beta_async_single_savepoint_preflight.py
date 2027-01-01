import asyncio
import pytest
from pyweb.database_async_session import async_savepoint, async_savepoint_timeout


def test_lazy_single_savepoint_callback_rejected_before_session_access():
    class Session:
        def in_transaction(self):
            raise AssertionError("Session must not be accessed")
    def lazy(session):
        yield 1
    async def lazy_async(session):
        yield 1
    async def exercise():
        for callback in (lazy, lazy_async):
            with pytest.raises(TypeError, match="completed callback"):
                await async_savepoint(Session(), callback)
            with pytest.raises(TypeError, match="completed callback"):
                await async_savepoint_timeout(Session(), callback)
    asyncio.run(exercise())
