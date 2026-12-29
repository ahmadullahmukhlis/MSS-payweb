import asyncio
import pytest
from pyweb import database_async_session as db


def test_timeout_checks_transaction_before_flushing(monkeypatch):
    async def run():
        class Transaction:
            is_active = True
        class Session:
            def __init__(self):
                self.owned = Transaction()
                self.nested = False
                self.flushes = 0
            def get_transaction(self):
                return self.owned
            def in_nested_transaction(self):
                return self.nested
            async def flush(self):
                self.flushes += 1
        session = Session()
        async def execute(factory, callback):
            return await callback(session)
        monkeypatch.setattr(db, "async_run_transaction", execute)
        async def ended(current):
            current.owned.is_active = False
        async def replaced(current):
            current.owned = Transaction()
        async def nested(current):
            current.nested = True
        for callback in (ended, replaced, nested):
            session = Session()
            with pytest.raises(RuntimeError, match="Callback"):
                await db.async_transaction_timeout(None, callback)
            assert session.flushes == 0
        session = Session()
        async def valid(current):
            return 7
        assert await db.async_transaction_timeout(None, valid) == 7
        assert session.flushes == 1
    asyncio.run(run())
