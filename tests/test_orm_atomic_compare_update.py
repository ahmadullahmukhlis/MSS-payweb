import asyncio
import pytest
from sqlalchemy import Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Database,Model,SoftDeletes

class CompareRecord(Model,SoftDeletes):
    __tablename__="orm_atomic_compare_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    version:Mapped[int]=mapped_column(Integer)
    label:Mapped[str|None]=mapped_column(String,nullable=True)

def test_compare_update():
    db=Database("sqlite://")
    try:
        CompareRecord.__table__.create(db.engine)
        with db.transaction() as s:
            row=CompareRecord.create(s,id=1,version=1,label=None)
            allowed=("version","label")
            assert CompareRecord.compare_and_update(s,1,{"version":1,"label":None},{"version":2,"label":"new"},allowed=allowed)
            assert row.version==2
            assert not CompareRecord.compare_and_update(s,1,{"version":1},{"version":3},allowed=allowed)
            assert not CompareRecord.compare_and_update(s,99,{"version":1},{"version":3},allowed=allowed)
            with pytest.raises(ValueError):
                CompareRecord.compare_and_update(s,1,{"version":2},{"id":2},allowed=(*allowed,"id"))
            with pytest.raises(ValueError):
                CompareRecord.compare_and_update(s,1,{},{"version":3},allowed=allowed)
            row.delete(s)
            assert not CompareRecord.compare_and_update(s,1,{"version":2},{"version":3},allowed=allowed)
    finally:db.dispose()

def test_async_compare_update():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(CompareRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                await CompareRecord.create_async(s,id=1,version=1,label=None)
                assert await CompareRecord.compare_and_update_async(s,1,{"version":1},{"version":2},allowed=("version",))
                assert not await CompareRecord.compare_and_update_async(s,1,{"version":1},{"version":3},allowed=("version",))
        finally:await engine.dispose()
    asyncio.run(run())
