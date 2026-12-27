import asyncio
import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from unittest.mock import AsyncMock
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class ProjectionSelectionRecord(Model):
    __tablename__="orm_async_projection_selection_records"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str|None]=mapped_column(String,nullable=True)

def test_selection():
    engine=create_engine("sqlite://")
    try:
        ProjectionSelectionRecord.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([ProjectionSelectionRecord(id=1,label="a"),ProjectionSelectionRecord(id=2)])
            s.flush()
            q=AsyncQuery(ProjectionSelectionRecord,None)
            for query,expected in [(q.where_not_distinct_from("label",None),[2]),(q.where_key_not(1),[2]),(q.where_all(ProjectionSelectionRecord.id>0,ProjectionSelectionRecord.id<2),[1]),(q.where_none(ProjectionSelectionRecord.id==1),[2])]:
                assert [r.id for r in s.scalars(query.statement)]==expected
    finally:engine.dispose()

def test_projection():
    async def run():
        q=AsyncQuery(ProjectionSelectionRecord,None)
        q.select_fields=AsyncMock(return_value=[{"id":1,"label":"a"}])
        assert await q.pluck_tuples(["id","label"])==[(1,"a")]
        assert await q.pluck_map("label","id")=={1:"a"}
        q.select_fields.return_value=[{"id":1,"label":"a"},{"id":1,"label":"b"}]
        with pytest.raises(ValueError):await q.pluck_map("label","id")
        with pytest.raises(ValueError):await q.first_n(0)
    asyncio.run(run())
