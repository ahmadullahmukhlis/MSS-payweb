import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,MetaData,select
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.orm_pivot_detach_rows import detachment_async_authorized

def test_detach_rollback_and_scope():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        metadata=MetaData()
        pivot=Table("async_detach",metadata,Column("owner",Integer,primary_key=True),Column("member",Integer,primary_key=True))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(metadata.create_all)
                await conn.execute(pivot.insert(),[{"owner":1,"member":1},{"owner":1,"member":2},{"owner":2,"member":1}])
                async def detach(ids,policy):
                    return await detachment_async_authorized(conn,pivot,"owner","member",1,ids,actor="owner",authorize=policy)
                with pytest.raises(PermissionError):await detach([1,2],lambda a,p,k:k==1)
                with pytest.raises(LookupError):await detach([1,3],lambda *args:True)
                assert len((await conn.execute(select(pivot))).all())==3
                assert await detach([1,2],lambda *args:True)==2
                assert (await conn.execute(select(pivot))).all()==[(2,1)]
        finally:await engine.dispose()
    asyncio.run(run())
