import asyncio
import pytest
from sqlalchemy import update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model

class Item(Model):
    __tablename__="async_model_refresh_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]

def test_async_refresh():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                item=await Item.create_async(s,id=1,label="old")
                await s.execute(update(Item).values(label="new").execution_options(synchronize_session=False))
                assert item.label=="old"
                assert await item.refresh_async(s,"label") is item
                assert item.label=="new"
                s.expunge(item)
                with pytest.raises(ValueError):await item.refresh_async(s)
        finally:await engine.dispose()
    asyncio.run(run())
