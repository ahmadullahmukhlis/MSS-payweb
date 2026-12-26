import asyncio
import pytest
from sqlalchemy import select,literal,union_all
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database_async_session import async_index_composite_rows

def test_composite_index():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with AsyncSession(engine) as s:
                stmt=select(literal(1).label("tenant"),literal(2).label("id"))
                assert await async_index_composite_rows(s,stmt,["tenant","id"])=={(1,2):{"tenant":1,"id":2}}
                duplicate=union_all(stmt,stmt).subquery()
                with pytest.raises(ValueError):await async_index_composite_rows(s,select(duplicate),["tenant","id"])
                with pytest.raises(ValueError):await async_index_composite_rows(s,stmt,["unknown"])
        finally:await engine.dispose()
    asyncio.run(run())
