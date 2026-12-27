import asyncio
import pytest
from sqlalchemy import Integer,String,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class AsyncReloadRecord(Model):
    __tablename__="orm_async_reload_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)

def test_async_refresh_options():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(AsyncReloadRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                row=AsyncReloadRecord(id=1,label="old")
                s.add(row)
                await s.flush()
                await s.execute(update(AsyncReloadRecord).where(AsyncReloadRecord.id==1).values(label="new").execution_options(synchronize_session=False))
                q=AsyncReloadRecord.async_query(s).where_key(1)
                assert await q.first() is row
                assert row.label=="old"
                assert await q.populate_existing().first() is row
                assert row.label=="new"
                pending=AsyncReloadRecord(id=2,label="pending")
                s.add(pending)
                assert await AsyncReloadRecord.async_query(s).where_key(2).without_autoflush().first() is None
                assert pending in s.new
                assert await AsyncReloadRecord.async_query(s).where_key(2).first() is pending
                assert not q.statement.get_execution_options().get("populate_existing")
        finally:await engine.dispose()
    asyncio.run(run())
