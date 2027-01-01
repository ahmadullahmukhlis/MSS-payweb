import asyncio
import pytest
from pyweb.database_async_session import async_savepoint_authorized


def test_invalid_savepoint_callback_never_invokes_policy():
    calls = []
    async def policy(actor):
        calls.append(actor)
        return True
    def lazy(session):
        yield 1
    async def exercise():
        with pytest.raises(TypeError, match="completed callback"):
            await async_savepoint_authorized(object(), lazy, actor="alice", authorize=policy)
        assert calls == []
        async def lazy_policy(actor):
            yield True
        with pytest.raises(PermissionError):
            await async_savepoint_authorized(object(), lambda session: None, actor="alice", authorize=lazy_policy)
    asyncio.run(exercise())
