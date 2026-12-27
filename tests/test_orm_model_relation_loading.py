import asyncio
import pytest
from sqlalchemy import Integer, ForeignKey, create_engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, Session
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model

class LoadingParent(Model):
    __tablename__="orm_loading_parent"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    children:Mapped[list["LoadingChild"]]=relationship(back_populates="parent")

class LoadingChild(Model):
    __tablename__="orm_loading_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_loading_parent.id"))
    parent:Mapped[LoadingParent]=relationship(back_populates="children")

def test_sync_loading():
    engine=create_engine("sqlite://")
    try:
        LoadingParent.__table__.create(engine)
        LoadingChild.__table__.create(engine)
        with Session(engine) as s:
            row=LoadingParent(children=[LoadingChild()])
            s.add(row);s.flush()
            s.expire(row,["children"])
            assert row.unloaded_relations()==("children",)
            assert row.loaded_relations()==()
            with pytest.raises(ValueError):row.get_loaded_relation("children")
            assert LoadingParent.relation_target("children") is LoadingChild
            assert LoadingParent.relation_is_collection("children")
            assert not LoadingChild.relation_is_collection("parent")
            assert row.load_missing_relations(s,"children") is row
            assert row.loaded_relations()==("children",)
            assert len(row.get_loaded_relation("children"))==1
            assert row.require_loaded_relations("children") is row
            assert row.load_relations(s,"children") is row
    finally:engine.dispose()

def test_async_loading():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(LoadingParent.__table__.create)
                await conn.run_sync(LoadingChild.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                row=LoadingParent(children=[LoadingChild()])
                s.add(row);await s.flush()
                s.expire(row,["children"])
                assert await row.load_missing_relations_async(s,"children") is row
                assert len(row.get_loaded_relation("children"))==1
                assert await row.load_relations_async(s,"children") is row
        finally:await engine.dispose()
    asyncio.run(run())
