import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,MetaData,select
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.orm_query_column_pluck import pluck_async,pluck_async_optional_one

def test_async_projection():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        metadata=MetaData()
        table=Table("pluck_async_items",metadata,Column("k",Integer),Column("v",Integer))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(metadata.create_all)
                await conn.execute(table.insert(),[{"k":1,"v":10},{"k":1,"v":20}])
            async with AsyncSession(engine) as session:
                stmt=select(table).order_by(table.c.v)
                assert await pluck_async(session,stmt,table.c.v)==[10,20]
                with pytest.raises(ValueError):await pluck_async(session,stmt,table.c.v,key_column=table.c.k)
                assert await pluck_async(session,stmt,table.c.v,key_column=table.c.k,duplicates="last")=={1:20}
                with pytest.raises(LookupError):await pluck_async_optional_one(session,stmt,table.c.v)
                assert await pluck_async_optional_one(session,stmt.where(table.c.k==2),table.c.v,default=0)==0
        finally:await engine.dispose()
    asyncio.run(run())
