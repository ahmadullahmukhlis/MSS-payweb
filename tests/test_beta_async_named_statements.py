import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_execute_named_transaction


def test_async_named_statement_transactions_roll_back():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            stmt = text("INSERT INTO sample VALUES (:id)")
            assert await async_execute_named_transaction(factory, {"first": (stmt, {"id": 1})}) == {"first": 1}
            with pytest.raises(IntegrityError):
                await async_execute_named_transaction(factory, {"second": (stmt, {"id": 2}), "duplicate": (stmt, {"id": 1})})
            async with factory.begin() as session:
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 1
        finally:
            await engine.dispose()
    asyncio.run(exercise())
