import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from pyweb.database_async_session import async_transaction_batch


def test_async_batch_owns_commit_and_rolls_back_partial_work(tmp_path):
    async def run():
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "batch.db"))
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE batch_rows (value INTEGER)"))

            async def first(session):
                await session.execute(text("INSERT INTO batch_rows VALUES (1)"))
                return 1

            async def premature(session):
                await session.execute(text("INSERT INTO batch_rows VALUES (2)"))
                await session.commit()

            async def count():
                async with factory() as session:
                    return await session.scalar(text("SELECT COUNT(*) FROM batch_rows"))

            with pytest.raises(RuntimeError, match="must not commit batch transaction"):
                await async_transaction_batch(factory, [first, premature])
            assert await count() == 0

            async def nested(session):
                async with session.begin_nested():
                    await session.execute(text("INSERT INTO batch_rows VALUES (3)"))
                return 3

            assert await async_transaction_batch(factory, [first, nested]) == (1, 3)
            assert await count() == 2
        finally:
            await engine.dispose()

    asyncio.run(run())
