import asyncio

import pytest
from sqlalchemy import literal, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from pyweb.database_async_session import async_pluck, async_scalar_value


def test_projection_shape_is_checked_even_for_empty_queries():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with async_sessionmaker(engine)() as session:
                one = select(literal(7).label("value"))
                two = select(literal(7).label("first"), literal(8).label("second"))
                assert await async_pluck(session, one) == [7]
                assert await async_pluck(session, one.limit(0)) == []
                assert await async_scalar_value(session, one) == 7
                for statement in (two, two.limit(0)):
                    for operation in (async_pluck, async_scalar_value):
                        with pytest.raises(ValueError, match="Expected one projected column"):
                            await operation(session, statement)
        finally:
            await engine.dispose()
    asyncio.run(run())
