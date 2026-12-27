import asyncio
import pytest
from sqlalchemy import ForeignKey,Integer
from sqlalchemy.orm import Mapped,mapped_column,relationship
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model,SoftDeletes

class TrashLoadParent(Model):
    __tablename__="orm_async_trashload_parent"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    children:Mapped[list["TrashLoadChild"]]=relationship()

class TrashLoadChild(Model,SoftDeletes):
    __tablename__="orm_async_trashload_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_async_trashload_parent.id"))

def test_async_trashed_loading():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                for model in (TrashLoadParent,TrashLoadChild):await conn.run_sync(model.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                child=TrashLoadChild(id=2)
                s.add(TrashLoadParent(id=1,children=[TrashLoadChild(id=1),child]))
                await s.flush()
                await child.delete_async(s)
            async with factory() as s:
                q=TrashLoadParent.async_query(s)
                row=await q.with_related("children").first()
                assert [c.id for c in row.children]==[1]
                s.expunge_all()
                row=await q.with_related_trashed("children").first()
                assert {c.id for c in row.children}=={1,2}
                for names in ((),("unknown",),("children","children")):
                    with pytest.raises(ValueError):q.with_related_trashed(*names)
        finally:await engine.dispose()
    asyncio.run(run())
