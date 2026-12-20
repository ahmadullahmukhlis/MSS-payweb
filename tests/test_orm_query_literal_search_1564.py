import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,String,Integer,select
from pyweb.orm_query_literal_search import literal_search
def test_search():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True),Column("name",String))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"name":"A_1"},{"id":2,"name":"AB1"},{"id":3,"name":"100%"}])
        run=lambda term:c.execute(literal_search(select(t.c.id),[t.c.name],term)).scalars().all()
        assert run("a_")==[1]
        assert run("%")==[3]
        assert run("missing")==[]
        with pytest.raises(ValueError): run("")
        with pytest.raises(ValueError): literal_search(select(t),[],"x")
