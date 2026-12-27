import asyncio
import pytest
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model

class AsyncLifecycleRecord(Model):
    __tablename__="orm_async_lifecycle_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    code:Mapped[str]=mapped_column(String,unique=True)
    label:Mapped[str]=mapped_column(String)

def test_async_model_lifecycle():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(AsyncLifecycleRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            allowed=("code","label")
            async with factory.begin() as s:
                row=await AsyncLifecycleRecord.first_or_new_async(s,{"code":"a"},{"label":"old"},allowed=allowed)
                assert row.is_transient()
                row=await AsyncLifecycleRecord.first_or_create_async(s,{"code":"a"},{"label":"old"},allowed=allowed)
                assert row.is_persistent()
                assert await AsyncLifecycleRecord.update_or_create_async(s,{"code":"a"},{"label":"new"},allowed=allowed) is row
                assert await row.fresh_async(s) is row
                await row.expire_fields_async(s,"label")
                assert "label" in row.unloaded_fields()
                await row.refresh_async(s,"label")
                await row.fill_and_save_async(s,{"label":"saved"},allowed=allowed)
                assert await row.save_if_unchanged_async(s,{"label":"saved"},{"label":"changed"},allowed=allowed)
                assert not await row.save_if_unchanged_async(s,{"label":"saved"},{"label":"bad"},allowed=allowed)
                clone=await row.replicate_async(s,allowed=allowed,overrides={"code":"b"})
                assert clone.is_transient() and clone.code=="b"
                assert await AsyncLifecycleRecord.find_many_async(s,[row.id])==[row]
                assert await AsyncLifecycleRecord.find_or_fail_async(s,row.id) is row
        finally:
            await engine.dispose()
    asyncio.run(run())
