import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_execute_named_transaction


def test_mismatched_expected_count_rolls_back_prior_operations():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as connection:
                await connection.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            operations = {"insert": (text("INSERT INTO sample VALUES (1)"), {}),
                          "delete": (text("DELETE FROM sample WHERE id=2"), {})}
            with pytest.raises(ValueError, match="Unexpected row count"):
                await async_execute_named_transaction(factory, operations, expected_counts={"delete": 1})
            async with factory.begin() as session:
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 0
            assert await async_execute_named_transaction(factory, operations, expected_counts={"insert": 1, "delete": 0}) == {"insert": 1, "delete": 0}
        finally:
            await engine.dispose()
    asyncio.run(exercise())
