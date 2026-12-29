import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_savepoint_scope


def test_savepoint_context_rejects_unfinished_nested_scope():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE records (id INTEGER)"))
            async with factory.begin() as session:
                await session.execute(text("INSERT INTO records VALUES (1)"))
                with pytest.raises(RuntimeError, match="nested transaction open"):
                    async with async_savepoint_scope(session):
                        await session.execute(text("INSERT INTO records VALUES (2)"))
                        await session.begin_nested()
                assert await session.scalar(text("SELECT COUNT(*) FROM records")) == 1
                async with async_savepoint_scope(session):
                    async with session.begin_nested():
                        await session.execute(text("INSERT INTO records VALUES (3)"))
                assert await session.scalar(text("SELECT SUM(id) FROM records")) == 4
        finally:
            await engine.dispose()
    asyncio.run(run())
