import asyncio
import pytest
from sqlalchemy import select, literal
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_select_rows, async_first_row, async_sole_row, async_stream_rows


def test_async_mapping_queries_reject_ambiguous_explicit_labels():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with async_sessionmaker(engine)() as session:
                bad = select(literal(1).label("key"), literal(2).label("key")).limit(0)
                for helper in (async_select_rows, async_first_row, async_sole_row):
                    with pytest.raises(ValueError, match="Ambiguous projected column labels"):
                        await helper(session, bad)
                with pytest.raises(ValueError, match="Ambiguous projected column labels"):
                    async for _ in async_stream_rows(session, bad):
                        pass
                good = select(literal(1).label("key"), literal(2).label("value"))
                assert await async_select_rows(session, good) == [{"key": 1, "value": 2}]
                assert await async_first_row(session, good) == {"key": 1, "value": 2}
        finally:
            await engine.dispose()
    asyncio.run(run())
