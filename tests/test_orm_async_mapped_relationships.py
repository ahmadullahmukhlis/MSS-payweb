import asyncio
import pytest
from sqlalchemy import ForeignKey,Integer
from sqlalchemy.orm import Mapped,mapped_column,relationship
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class MappedParent(Model):
    __tablename__="orm_async_mapped_parent"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    children:Mapped[list["MappedChild"]]=relationship()
    notes:Mapped[list["MappedNote"]]=relationship()

class MappedChild(Model):
    __tablename__="orm_async_mapped_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_async_mapped_parent.id"))

class MappedNote(Model):
    __tablename__="orm_async_mapped_note"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_async_mapped_parent.id"))

def test_async_mapped_relationships():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                for model in (MappedParent,MappedChild,MappedNote):
                    await conn.run_sync(model.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as session:
                session.add_all([MappedParent(id=1,children=[MappedChild(id=10)],notes=[MappedNote()]),MappedParent(id=2,children=[MappedChild(id=20)]),MappedParent(id=3)])
                await session.flush()
                q=MappedParent.async_query(session)
                assert await q.where_has_mapped({"children":[],"notes":[]}).count()==1
                assert await q.where_has_mapped({"children":[MappedChild.id==20],"notes":[]},match_all=False).count()==2
                assert await q.where_lacks_mapped({"children":[],"notes":[]}).count()==1
                assert await q.where_lacks_mapped({"children":[MappedChild.id==10]}).count()==2
                assert await q.count()==3
                with pytest.raises(ValueError):q.where_has_mapped({})
                with pytest.raises(ValueError):q.where_has_mapped({"unknown":[]})
                with pytest.raises(ValueError):q.where_has_mapped({"children":None})
                with pytest.raises(ValueError):q.where_lacks_mapped({})
        finally:
            await engine.dispose()
    asyncio.run(run())
