import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from pyweb.database_async_session import async_savepoint


def test_savepoint_rejects_session_commit_and_preserves_outer_transaction(tmp_path):
    async def run():
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "savepoint.db"))
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE savepoint_rows (value INTEGER)"))
            async with factory.begin() as session:
                await session.execute(text("INSERT INTO savepoint_rows VALUES (1)"))

                async def premature(current):
                    await current.execute(text("INSERT INTO savepoint_rows VALUES (2)"))
                    await current.commit()

                with pytest.raises(RuntimeError, match="must not commit owned savepoint"):
                    await async_savepoint(session, premature)
                assert session.in_transaction()
                assert await session.scalar(text("SELECT COUNT(*) FROM savepoint_rows")) == 1

                async def normal(current):
                    async with current.begin_nested():
                        await current.execute(text("INSERT INTO savepoint_rows VALUES (3)"))
                    return 3

                assert await async_savepoint(session, normal) == 3
            async with factory() as session:
                assert (await session.execute(text("SELECT value FROM savepoint_rows ORDER BY value"))).scalars().all() == [1, 3]
        finally:
            await engine.dispose()
    asyncio.run(run())
