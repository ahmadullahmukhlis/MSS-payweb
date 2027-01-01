import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_transaction_named


def test_named_transactions_return_ordered_results_and_roll_back():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            async def insert(session):
                await session.execute(text("INSERT INTO sample VALUES (1)"))
                return "inserted"
            async def count(session):
                return await session.scalar(text("SELECT COUNT(*) FROM sample"))
            async def fail(session):
                await session.execute(text("INSERT INTO sample VALUES (2)"))
                raise RuntimeError("rollback")
            result = await async_transaction_named(factory, {"insert": insert, "count": count})
            assert list(result.items()) == [("insert", "inserted"), ("count", 1)]
            with pytest.raises(RuntimeError, match="rollback"):
                await async_transaction_named(factory, {"fail": fail})
            assert await async_transaction_named(factory, {"count": count}) == {"count": 1}
        finally:
            await engine.dispose()
    asyncio.run(exercise())
