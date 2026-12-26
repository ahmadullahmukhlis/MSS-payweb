import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database_transactional_chunk_insert import insertion_async_chunks,insertion_policy

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_authorized_chunk_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_async_chunks():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            policy=insertion_policy(Item,allowed=["id","name"],required=["id","name"],unique=["id"])
            async with AsyncSession(engine) as s,s.begin():
                rows=[{"id":1,"name":"a"},{"id":2,"name":"b"}]
                async def deny(actor,row):return row["id"]==1
                with pytest.raises(PermissionError):await insertion_async_chunks(s,Item,rows,policy,actor="owner",authorize=deny,chunk_size=1)
                assert (await s.scalars(select(Item))).all()==[]
                async def allow(actor,row):
                    row["name"]="mutated"
                    return True
                result=await insertion_async_chunks(s,Item,rows,policy,actor="owner",authorize=allow,chunk_size=1)
                assert [item.name for item in result]==["a","b"]
        finally:await engine.dispose()
    asyncio.run(run())
