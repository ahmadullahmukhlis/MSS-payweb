import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_keyset_checkpoint_runner import checkpoint_async_page,CheckpointResult

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_checkpoint_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]

def test_async_checkpoint():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine,expire_on_commit=False) as session,session.begin():
                session.add_all([Item(id=1,value=0),Item(id=2,value=0)])
                await session.flush()
                async def handler(s,rows):
                    for row in rows:row.value=10
                with pytest.raises(RuntimeError,match="Checkpoint conflict"):
                    await checkpoint_async_page(session,Item,handler,lambda s:None,lambda *args:False,size=1)
                row=await session.get(Item,1)
                await session.refresh(row)
                assert row.value==0
                assert await checkpoint_async_page(session,Item,handler,lambda s:None,lambda *args:True,size=1)==CheckpointResult(1,1,1)
                assert row.value==10
        finally:await engine.dispose()
    asyncio.run(run())
