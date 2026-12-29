import asyncio
from contextlib import asynccontextmanager
import pytest
from pyweb import database_async_session as db


def test_single_savepoint_helpers_check_ownership_before_flush(monkeypatch):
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
        async def broken(session):
            session.owned.is_active = False
        async def replaced(session):
            session.owned = Transaction()
        async def valid(session):
            return 3
        for helper in (db.async_savepoint, db.async_savepoint_timeout):
            for callback in (broken, replaced):
                session = Session()
                with pytest.raises(RuntimeError, match="ended or replaced"):
                    await helper(session, callback)
                assert session.flushes == 0
            session = Session()
            assert await helper(session, valid) == 3
            assert session.flushes == 1
    asyncio.run(run())
