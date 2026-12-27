import asyncio
import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model,SoftDeletes

class DeletedLookup(Model,SoftDeletes):
    __tablename__="orm_async_deleted_lookup"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_deleted_retrieval():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(DeletedLookup.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                a,b=DeletedLookup(id=1),DeletedLookup(id=2)
                s.add_all([a,b]);await s.flush()
                await a.delete_async(s)
                q=DeletedLookup.async_query(s)
                assert await q.count_trashed()==1
                assert [r.id for r in await q.get_trashed()]==[1]
                assert await q.find_trashed(1) is a
                assert await q.find_trashed(2) is None
                assert await q.trashed_exists()
                assert not await q.where_key(2).trashed_exists()
                assert await q.count()==1
                with pytest.raises(ValueError):await q.get_trashed(maximum=0)
        finally:await engine.dispose()
    asyncio.run(run())
