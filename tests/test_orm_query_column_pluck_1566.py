import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String,select
from pyweb.orm_query_column_pluck import pluck
def test_pluck():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True),Column("name",String))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"name":"a"},{"id":2,"name":"a"}])
        q=select(t).order_by(t.c.id)
        assert pluck(c,q,t.c.name)==["a","a"]
        assert pluck(c,q,t.c.name,key_column=t.c.id)=={1:"a",2:"a"}
        assert pluck(c,q.where(t.c.id==3),t.c.name)==[]
        with pytest.raises(ValueError): pluck(c,q,t.c.id,key_column=t.c.name)
        with pytest.raises(ValueError): pluck(c,q,t.c.name,maximum=1)
