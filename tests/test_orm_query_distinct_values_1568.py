import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String,select
from pyweb.orm_query_distinct_values import distinct_values

def test_distinct():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    t=Table("items",metadata,Column("id",Integer,primary_key=True),Column("kind",String))
    metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(t.insert(),[{"id":1,"kind":"a"},{"id":2,"kind":"a"},{"id":3,"kind":"b"}])
        q=select(t)
        assert set(c.execute(distinct_values(q,[t.c.kind])).scalars())=={"a","b"}
        assert len(c.execute(distinct_values(q,[t.c.kind],maximum=1)).all())==1
        assert c.execute(distinct_values(q.where(t.c.id==9),[t.c.kind])).all()==[]
        with pytest.raises(ValueError): distinct_values(q,[])
        with pytest.raises(ValueError): distinct_values(q,[t.c.kind],maximum=0)
