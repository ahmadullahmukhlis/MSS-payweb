import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from sqlalchemy.exc import IntegrityError
from pyweb.orm_query_savepoint import savepoint_async_batch,savepoint_batch_summary

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_savepoint_items"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_async_batch_rollback_and_continue():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as session,session.begin():
                def add(id):
                    async def operation(s):
                        s.add(Item(id=id))
                        return id
                    return operation
                report=await savepoint_async_batch(session,[("a",add(1)),("duplicate",add(1)),("b",add(2))],recover=(IntegrityError,))
                assert savepoint_batch_summary(report)=={"completed":("a","b"),"failed":("duplicate",)}
                assert (await session.scalars(select(Item.id).order_by(Item.id))).all()==[1,2]
        finally:await engine.dispose()
    asyncio.run(run())
