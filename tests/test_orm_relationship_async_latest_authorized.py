import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,MetaData
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.orm_relationship_latest_row import related_async_latest_map

def test_async_latest():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        meta=MetaData()
        table=Table("related_async_latest",meta,Column("id",Integer,primary_key=True),Column("parent",Integer),Column("stamp",Integer))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(meta.create_all)
                await conn.execute(table.insert(),[{"id":1,"parent":1,"stamp":10},{"id":2,"parent":1,"stamp":10},{"id":3,"parent":2,"stamp":20}])
                async def read(policy):return await related_async_latest_map(conn,table,"parent","stamp","id",[1,3],actor="owner",authorize=policy,fields=["parent","id"])
                with pytest.raises(PermissionError):await read(lambda actor,key:key==1)
                assert await read(lambda *args:True)=={1:{"parent":1,"id":2},3:None}
        finally:await engine.dispose()
    asyncio.run(run())
