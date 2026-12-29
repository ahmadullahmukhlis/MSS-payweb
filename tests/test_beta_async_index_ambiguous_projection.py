import asyncio
import pytest
from sqlalchemy import literal, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_index_rows, async_index_composite_rows


def test_index_rejects_duplicate_projection_labels_even_without_rows():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with async_sessionmaker(engine)() as session:
                statement = select(literal(1).label("id"), literal(2).label("id"))
                for query in (statement, statement.limit(0)):
                    with pytest.raises(ValueError, match="Ambiguous projected column labels"):
                        await async_index_rows(session, query, "id")
                    with pytest.raises(ValueError, match="Ambiguous projected column labels"):
                        await async_index_composite_rows(session, query, ["id"])
                valid = select(literal(1).label("id"), literal(2).label("value"))
                assert await async_index_rows(session, valid, "id") == {1: {"id": 1, "value": 2}}
                assert await async_index_composite_rows(session, valid, ["id"]) == {(1,): {"id": 1, "value": 2}}
        finally:
            await engine.dispose()
    asyncio.run(run())
