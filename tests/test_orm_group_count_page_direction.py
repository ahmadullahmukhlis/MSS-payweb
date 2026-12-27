import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from sqlalchemy.orm import Session
from pyweb.orm_query_group_counts import group_count_page

def test_ascending_frequency_page():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("frequency_direction",meta,Column("category",Integer))
    try:
        meta.create_all(engine)
        with Session(engine) as s:
            s.execute(t.insert(),[{"category":v} for v in (1,1,2,3,3,3)])
            assert group_count_page(s,select(t),["category"],limit=1,descending=False)["rows"]==({"category":2,"row_count":1},)
            assert group_count_page(s,select(t),["category"],limit=1)["rows"]==({"category":3,"row_count":3},)
            with pytest.raises(ValueError):group_count_page(s,select(t),["category"],descending=1)
    finally:engine.dispose()
