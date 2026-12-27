import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_query_null_policy import null_pattern_filter

def test_null_patterns():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("null_pattern_filter_rows",meta,Column("id",Integer,primary_key=True),Column("a",Integer),Column("b",Integer))
    try:
        with engine.begin() as c:
            meta.create_all(c)
            c.execute(t.insert(),[{"id":1,"a":1,"b":2},{"id":2,"a":1,"b":None},{"id":3,"a":None,"b":None}])
            for pattern,expected in [("complete",[1]),("partial",[2]),("empty",[3])]:
                assert c.scalars(null_pattern_filter(select(t.c.id),t.c,["a","b"],pattern)).all()==expected
            with pytest.raises(ValueError):null_pattern_filter(select(t),t.c,["a"],"unknown")
    finally:engine.dispose()
