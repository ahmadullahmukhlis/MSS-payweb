import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from sqlalchemy.orm import Session
from pyweb import orm_query_null_policy as m

@pytest.fixture
def db():
    e=create_engine("sqlite://")
    meta=MetaData()
    t=Table("null_count_admission",meta,Column("id",Integer,primary_key=True),Column("a",Integer),Column("b",Integer))
    meta.create_all(e)
    with Session(e) as s:
        s.execute(t.insert(),[{"id":1,"a":1,"b":2},{"id":2,"a":None,"b":2},{"id":3,"a":None,"b":None}])
        yield s,t
    e.dispose()

def test_filter_inventory(db):
    s,t=db
    for rows in ({"a":True},"ab",None,[("a",)],[([],True)],[("a",True),("a",False)]):
        with pytest.raises(ValueError):m.apply_null_filters(select(t),t.c,rows)
    with pytest.raises(ValueError):m.null_field_selection(t.c,[[]])

def test_authorized_filters(db):
    s,t=db
    with pytest.raises(PermissionError):m.null_authorized_filters(select(t),t.c,[("a",True)],actor=1,authorize=lambda *_:False)
    stmt=m.null_authorized_filters(select(t.c.id),t.c,[("a",True)],actor=1,authorize=lambda *_:True)
    assert s.scalars(stmt.order_by(t.c.id)).all()==[2,3]

def test_null_count_range(db):
    s,t=db
    stmt=m.null_count_filter(select(t.c.id),t.c,["a","b"],minimum=1,maximum=1)
    assert s.scalars(stmt).all()==[2]
    with pytest.raises(ValueError):m.null_count_filter(select(t),t.c,["a"],maximum=2)

def test_histogram_preserves_scope(db):
    s,t=db
    assert m.null_count_histogram(s,select(t).where(t.c.id>1),t.c,["a","b"])=={1:1,2:1}
