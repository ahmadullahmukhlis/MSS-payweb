import asyncio
import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model,SoftDeletes

class AsyncRestoreRecord(Model,SoftDeletes):
    __tablename__="orm_async_bulk_restore_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_async_scoped_restore():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(AsyncRestoreRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory() as session:
                with pytest.raises(RuntimeError):
                    await AsyncRestoreRecord.async_query(session).bulk_restore()
            async with factory.begin() as session:
                rows=[AsyncRestoreRecord(id=i) for i in range(1,4)]
                session.add_all(rows)
                await session.flush()
                await rows[0].delete_async(session)
                await rows[1].delete_async(session)
                q=AsyncRestoreRecord.async_query(session)
                assert await q.where_key(1).bulk_restore()==1
                assert await q.where_key(1).bulk_restore()==0
                assert await q.count()==2
                assert await q.only_trashed().count()==1
                with pytest.raises(ValueError):await q.limit(1).bulk_restore()
                assert await q.bulk_restore()==1
                assert await q.count()==3
        finally:await engine.dispose()
    asyncio.run(run())
