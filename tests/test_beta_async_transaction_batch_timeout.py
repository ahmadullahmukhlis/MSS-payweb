import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_transaction_named


def test_transaction_batch_deadline_rolls_back_all_steps():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            async def insert(session):
                await session.execute(text("INSERT INTO sample VALUES (1)"))
            async def slow(session):
                await asyncio.sleep(1)
            with pytest.raises(TimeoutError):
                await async_transaction_named(factory, {"insert": insert, "slow": slow}, seconds=0.1)
            async with factory.begin() as session:
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 0
        finally:
            await engine.dispose()
    asyncio.run(exercise())
