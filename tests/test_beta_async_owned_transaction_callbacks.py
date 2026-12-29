import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from pyweb.database_async_session import async_run_transaction, async_transaction_timeout


def test_owned_async_transaction_callbacks(tmp_path):
    async def run():
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "owned.db"))
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE owned_rows (value INTEGER)"))

            async def count():
                async with factory() as session:
                    return await session.scalar(text("SELECT COUNT(*) FROM owned_rows"))

            async def early_commit(session):
                await session.execute(text("INSERT INTO owned_rows VALUES (1)"))
                await session.commit()

            for operation in (async_run_transaction, async_transaction_timeout):
                with pytest.raises(RuntimeError, match="must not commit batch transaction"):
                    await operation(factory, early_commit)
                assert await count() == 0

            async def write(session):
                await session.execute(text("INSERT INTO owned_rows VALUES (2)"))
                return 2

            assert await async_run_transaction(factory, write) == 2
            assert await async_transaction_timeout(factory, write) == 2
            assert await count() == 2

            async def slow(session):
                await write(session)
                await asyncio.sleep(10)

            with pytest.raises(TimeoutError):
                await async_transaction_timeout(factory, slow, seconds=0.05)
            assert await count() == 2
        finally:
            await engine.dispose()
    asyncio.run(run())
