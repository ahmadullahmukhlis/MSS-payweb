import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,String,MetaData,select
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.orm_pivot_attribute_update import pivot_attribute_async_batch

def test_async_batch_rollback():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        metadata=MetaData()
        pivot=Table("async_update_pivot",metadata,Column("owner",Integer,primary_key=True),Column("member",Integer,primary_key=True),Column("role",String))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(metadata.create_all)
                await conn.execute(pivot.insert(),[{"owner":1,"member":1,"role":"old"},{"owner":2,"member":1,"role":"other"}])
                async def change(rows):
                    return await pivot_attribute_async_batch(conn,pivot,"owner","member",1,rows,allowed=["role"],actor="owner",authorize=lambda *args:True)
                with pytest.raises(LookupError):await change([(1,{"role":"new"}),(2,{"role":"new"})])
                assert (await conn.execute(select(pivot.c.role).order_by(pivot.c.owner))).scalars().all()==["old","other"]
                assert await change([(1,{"role":"new"})])==1
                assert (await conn.execute(select(pivot.c.role).order_by(pivot.c.owner))).scalars().all()==["new","other"]
        finally:await engine.dispose()
    asyncio.run(run())
