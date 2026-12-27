import asyncio
import pytest
from sqlalchemy import ForeignKey,Integer,String,inspect
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import Mapped,mapped_column,relationship
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class ProjectedRoot(Model):
    __tablename__="orm_async_projected_root"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    detail:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)
    children:Mapped[list["ProjectedChild"]]=relationship()

class ProjectedChild(Model):
    __tablename__="orm_async_projected_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    root_id:Mapped[int]=mapped_column(ForeignKey("orm_async_projected_root.id"))

def test_projected_models():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                for model in (ProjectedRoot,ProjectedChild):await conn.run_sync(model.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as session:
                session.add(ProjectedRoot(label="visible",detail="deferred",secret="private",children=[ProjectedChild()]))
            async with factory() as session:
                q=ProjectedRoot.async_query(session)
                row=await q.select_only("label").without_lazy_relationships().first()
                assert row.label=="visible"
                assert {"detail","secret","children"}<=inspect(row).unloaded
                with pytest.raises(InvalidRequestError):_ = row.detail
                with pytest.raises(InvalidRequestError):_ = row.children
                for names in ((),("secret",),("label","label"),("unknown",)):
                    with pytest.raises(ValueError):q.select_only(*names)
                session.expunge_all()
                row=await q.select_only("label").without_lazy_relationships().with_related("children").first()
                assert len(row.children)==1
        finally:await engine.dispose()
    asyncio.run(run())
