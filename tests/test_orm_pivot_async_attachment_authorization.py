import asyncio
import pytest
from sqlalchemy import Table,Column,Integer,String,MetaData,select
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.orm_pivot_attach_rows import attachment_async_authorized

def test_authorized_pivot():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        metadata=MetaData()
        pivot=Table("async_pivot",metadata,Column("owner",Integer,primary_key=True),Column("member",Integer,primary_key=True),Column("role",String))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(metadata.create_all)
                rows=[(1,{"role":"reader"}),(2,{"role":"writer"})]
                async def deny(actor,parent,key,attrs):return key==1
                with pytest.raises(PermissionError):
                    await attachment_async_authorized(conn,pivot,"owner","member",1,rows,actor="owner",authorize=deny,allowed=["role"])
                assert (await conn.execute(select(pivot))).all()==[]
                async def allow(actor,parent,key,attrs):
                    attrs["role"]="changed"
                    return True
                assert await attachment_async_authorized(conn,pivot,"owner","member",1,rows,actor="owner",authorize=allow,allowed=["role"])==2
                assert (await conn.execute(select(pivot.c.role).order_by(pivot.c.member))).scalars().all()==["reader","writer"]
        finally:await engine.dispose()
    asyncio.run(run())
