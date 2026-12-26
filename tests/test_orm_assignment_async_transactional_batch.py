import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_mass_assignment_policy import AssignmentPolicy,assignment_validation_contract,assignment_create_async_batch

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_assignment_batch"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_batch_preflight():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            contract=assignment_validation_contract(Item,AssignmentPolicy(["name"]),{},required=["name"])
            async with AsyncSession(engine) as session,session.begin():
                rows=[{"name":"a"},{"name":"b"}]
                async def deny(actor,key,value):return value=="a"
                with pytest.raises(PermissionError):
                    await assignment_create_async_batch(session,Item,rows,contract,actor="owner",authorize=deny)
                assert (await session.scalars(select(Item))).all()==[]
                result=await assignment_create_async_batch(session,Item,rows,contract,actor="owner",authorize=lambda *args:True)
                assert [item.name for item in result]==["a","b"]
                assert all(item.id for item in result)
        finally:await engine.dispose()
    asyncio.run(run())
