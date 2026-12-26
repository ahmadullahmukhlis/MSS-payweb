import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_native_upsert import upsert_rows_async

class Item(Model):
    __tablename__="native_async_upsert_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]

def test_async_native_upsert():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s:
                options={"conflict":["id"],"allowed":["id","label"],"update":["label"]}
                with pytest.raises(RuntimeError):await upsert_rows_async(s,Item,[],**options)
                async with s.begin():
                    first=await upsert_rows_async(s,Item,[{"id":1,"label":"a"}],**options)
                    assert first.affected==1
                    await upsert_rows_async(s,Item,[{"id":1,"label":"b"}],**options)
                    assert await s.scalar(select(Item.label))=="b"
        finally:await engine.dispose()
    asyncio.run(run())
