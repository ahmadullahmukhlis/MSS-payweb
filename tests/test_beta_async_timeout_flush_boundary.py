import asyncio
import pytest
from pyweb import database_async_session as db


def test_transaction_timeout_covers_pending_flush(monkeypatch):
    async def run():
        class Transaction:
            is_active = True
        class Session:
            owned = Transaction()
            def get_transaction(self):
                return self.owned
            def in_nested_transaction(self):
                return False
            async def flush(self):
                await asyncio.sleep(0.1)
        async def execute(factory, callback):
            return await callback(Session())
        monkeypatch.setattr(db, "async_run_transaction", execute)
        async def callback(session):
            return "result"
        with pytest.raises(TimeoutError):
            await db.async_transaction_timeout(None, callback, seconds=0.01)
        assert await db.async_transaction_timeout(None, callback, seconds=1) == "result"
    asyncio.run(run())
