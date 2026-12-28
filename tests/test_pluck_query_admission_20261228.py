import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String,select,event
from pyweb import orm_query_column_pluck as m

@pytest.fixture
def data():
    e=create_engine("sqlite://")
    meta=MetaData()
    t=Table("pluck_policy",meta,Column("id",Integer,primary_key=True),Column("key",String))
    meta.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"key":"a"},{"id":2,"key":"a"},{"id":3,"key":None}])
        yield c,t
    e.dispose()

def test_zero_limit_and_offset_preserved(data):
    c,t=data;q=select(t).order_by(t.c.id)
    assert m.pluck_first(c,q.limit(0),t.c.id,default=-1)==-1
    assert m.pluck_first(c,q.offset(1),t.c.id)==2

def test_server_cap_and_existing_limit(data):
    c,t=data;statements=[]
    event.listen(c,"before_cursor_execute",lambda conn,cursor,sql,params,ctx,many:statements.append((sql,params)))
    assert m.pluck(c,select(t).limit(1),t.c.id,maximum=2)==[1]
    with pytest.raises(ValueError):m.pluck(c,select(t),t.c.id,maximum=1)
    assert "LIMIT" in statements[-1][0]

def test_null_key_policy(data):
    c,t=data
    with pytest.raises(ValueError):m.pluck(c,select(t).where(t.c.id==3),t.c.id,key_column=t.c.key,allow_null_keys=False)
    assert m.pluck(c,select(t).where(t.c.id==3),t.c.id,key_column=t.c.key)=={None:3}

def test_group_budget(data):
    c,t=data
    with pytest.raises(ValueError):m.pluck_group(c,select(t),t.c.id,t.c.key,max_per_group=1)

def test_ordered_pairs_preserve_duplicate_keys(data):
    c,t=data
    assert m.pluck_ordered_pairs(c,select(t).order_by(t.c.id),t.c.key,t.c.id)==[("a",1),("a",2),(None,3)]
