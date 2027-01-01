import asyncio
import pytest
from sqlalchemy import literal, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database_async_session import async_scalar_map


def test_scalar_map_validates_all_projections():
    async def exercise():
        class NoSession:
            async def stream(self, *args, **kwargs):
                raise AssertionError("SQL must not execute")
        with pytest.raises(ValueError):
            await async_scalar_map(NoSession(), {"ok": select(literal(1)), "bad": select(literal(1), literal(2))})
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with async_sessionmaker(engine)() as session:
                result = await async_scalar_map(session, {"one": select(literal(1).label("value")), "two": select(literal(2).label("value"))})
                assert list(result.items()) == [("one", 1), ("two", 2)]
        finally:
            await engine.dispose()
    asyncio.run(exercise())
