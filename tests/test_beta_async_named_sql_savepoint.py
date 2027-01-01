import asyncio
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_execute_named_savepoint


def test_expected_count_failure_rolls_back_only_savepoint():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as connection:
                await connection.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
            async with factory.begin() as session:
                await session.execute(text("INSERT INTO sample VALUES (1)"))
                ops = {"insert": (text("INSERT INTO sample VALUES (2)"), {}),
                       "delete": (text("DELETE FROM sample WHERE id=3"), {})}
                with pytest.raises(ValueError, match="Unexpected row count"):
                    await async_execute_named_savepoint(session, ops, expected_counts={"delete":1})
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 1
                assert await async_execute_named_savepoint(session, ops, expected_counts={"insert":1,"delete":0}) == {"insert":1,"delete":0}
            async with factory.begin() as session:
                assert await session.scalar(text("SELECT COUNT(*) FROM sample")) == 2
        finally:
            await engine.dispose()
    asyncio.run(exercise())
