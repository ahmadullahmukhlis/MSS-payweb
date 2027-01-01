import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_savepoint_named


def test_savepoint_batch_deadline_rolls_back_earlier_steps():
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
                async def slow(current):
                    await asyncio.sleep(1)
                with pytest.raises(TimeoutError):
                    await async_savepoint_named(session, {"insert": insert, "slow": slow}, seconds=0.1)
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 1
        finally:
            await engine.dispose()
    asyncio.run(exercise())
