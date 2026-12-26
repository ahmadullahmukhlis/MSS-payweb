import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model,SoftDeletes

class AsyncItem(Model,SoftDeletes):
    __tablename__="core_async_lifecycle_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_async_lifecycle():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(AsyncItem.__table__.create)
            async with AsyncSession(engine,expire_on_commit=False) as session:
                with pytest.raises(RuntimeError):await AsyncItem.create_async(session,name="x")
                async with session.begin():
                    item=await AsyncItem.create_async(session,name="a")
                    assert await AsyncItem.find_async(session,item.id) is item
                    item.name="b"
                    assert await item.save_async(session) is item
                    await item.delete_async(session)
                    assert await AsyncItem.find_async(session,item.id) is None
                    await item.restore_async(session)
                    assert await AsyncItem.find_async(session,item.id) is item
                    await item.delete_async(session,force=True)
                    assert await AsyncItem.find_async(session,item.id) is None
        finally:await engine.dispose()
    asyncio.run(run())
