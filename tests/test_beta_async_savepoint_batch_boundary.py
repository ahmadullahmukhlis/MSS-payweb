import asyncio
from contextlib import asynccontextmanager
import pytest
from pyweb import database_async_session as db


def test_ended_savepoint_prevents_flush_and_next_callback(monkeypatch):
    async def run():
        class Transaction:
            is_active = True
        class Session:
            def __init__(self):
                self.owned = Transaction()
                self.flushes = 0
            def get_nested_transaction(self):
                return self.owned
            async def flush(self):
                self.flushes += 1
        @asynccontextmanager
        async def scope(session):
            yield session
        monkeypatch.setattr(db, "async_savepoint_scope", scope)
        session = Session()
        invoked = []
        async def broken(current):
            current.owned.is_active = False
        async def next_callback(current):
            invoked.append(True)
        with pytest.raises(RuntimeError, match="ended or replaced"):
            await db.async_savepoint_batch(session, [broken, next_callback])
        assert session.flushes == 0
        assert not invoked
        session = Session()
        async def valid(current):
            return 1
        assert await db.async_savepoint_batch(session, [valid, valid]) == (1, 1)
        assert session.flushes == 2
    asyncio.run(run())
