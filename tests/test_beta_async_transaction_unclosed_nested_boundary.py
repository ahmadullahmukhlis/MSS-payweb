import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_transaction_batch


def test_async_batch_rejects_unclosed_savepoint_before_next_callback():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        invoked = []
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE records (id INTEGER)"))
            async def invalid(session):
                await session.execute(text("INSERT INTO records VALUES (1)"))
                await session.begin_nested()
            async def next_callback(session):
                invoked.append(True)
            with pytest.raises(RuntimeError, match="nested transaction open"):
                await async_transaction_batch(factory, [invalid, next_callback])
            assert not invoked
            async with factory() as session:
                assert await session.scalar(text("SELECT COUNT(*) FROM records")) == 0
            async def valid(session):
                async with session.begin_nested():
                    await session.execute(text("INSERT INTO records VALUES (2)"))
                return 2
            assert await async_transaction_batch(factory, [valid]) == (2,)
        finally:
            await engine.dispose()
    asyncio.run(run())
