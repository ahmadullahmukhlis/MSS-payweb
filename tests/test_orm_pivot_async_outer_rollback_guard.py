import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,String,MetaData,select
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.orm_pivot_attribute_update import pivot_attribute_async_batch

def test_outer_rollback():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        meta=MetaData()
        t=Table("pivot_attr_rollback",meta,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True),Column("role",String))
        try:
            async with engine.begin() as c:
                await c.run_sync(meta.create_all)
                await c.execute(t.insert().values(parent=1,child=2,role="old"))
            async with engine.connect() as c:
                async with c.begin() as tx:
                    assert await pivot_attribute_async_batch(c,t,"parent","child",1,[(2,{"role":"new"})],allowed=["role"],actor="owner",authorize=lambda *args:True)==1
                    await tx.rollback()
                assert await c.scalar(select(t.c.role))=="old"
        finally:await engine.dispose()
    asyncio.run(run())
