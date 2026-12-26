import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.orm_query_savepoint import savepoint_async_batch

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_savepoint_outer_rollback"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_outer_rollback():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as session:
                async with session.begin():
                    async def add(s):s.add(Item(id=1))
                    result=await savepoint_async_batch(session,[("add",add)])
                    assert result["add"]["ok"]
                    await session.rollback()
                assert (await session.scalars(select(Item))).all()==[]
        finally:await engine.dispose()
    asyncio.run(run())
