import asyncio

import pytest
from sqlalchemy import literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from pyweb.database_async_session import async_index_rows


def test_index_validates_identity_even_for_empty_results():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with AsyncSession(engine) as session:
                statement = select(literal(1).label("id"), literal("value").label("name"))
                assert await async_index_rows(session, statement, "id") == {
                    1: {"id": 1, "name": "value"}
                }
                assert await async_index_rows(session, statement.limit(0), "id") == {}
                for query in (statement, statement.limit(0)):
                    with pytest.raises(ValueError, match="Missing identity column"):
                        await async_index_rows(session, query, "unknown")
                duplicate = union_all(statement, statement).subquery()
                with pytest.raises(ValueError, match="Duplicate or missing identity"):
                    await async_index_rows(session, select(duplicate), "id")
                with pytest.raises(ValueError, match="Duplicate or missing identity"):
                    await async_index_rows(session, select(literal(None).label("id")), "id")
        finally:
            await engine.dispose()

    asyncio.run(run())
