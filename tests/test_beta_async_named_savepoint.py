import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_savepoint_named


def test_named_savepoint_rollback_preserves_outer_transaction():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as connection:
                await connection.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            async with factory.begin() as session:
                await session.execute(text("INSERT INTO sample VALUES (1)"))
                async def insert(current):
                    await current.execute(text("INSERT INTO sample VALUES (2)"))
                    return 2
                async def fail(current):
                    raise RuntimeError("rollback")
                with pytest.raises(RuntimeError, match="rollback"):
                    await async_savepoint_named(session, {"insert": insert, "fail": fail})
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 1
                assert await async_savepoint_named(session, {"insert": insert}) == {"insert": 2}
        finally:
            await engine.dispose()
    asyncio.run(exercise())
