import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database_async_retry import AsyncTransactionRetry

def test_committed_hook_outcomes():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        seen=[]
        async def operation(s,hooks):
            seen.append(hooks)
            async def ok():return 1
            async def fail():raise ValueError("delivery failed")
            hooks.defer("ok",ok)
            hooks.defer("fail",fail)
        try:
            with pytest.raises(ExceptionGroup):
                await AsyncTransactionRetry().run(async_sessionmaker(engine),operation,dialect="sqlite",replay_safe=True,with_hooks=True)
            assert len(seen)==1
            assert seen[0].status()=={"state":"callback-failed","committed":True,"callbacks":{"ok":"completed","fail":"failed"}}
        finally:await engine.dispose()
    asyncio.run(run())
