import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_keyset_query import *
from pyweb.api_cursor_token import CursorCodec
@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("items",MetaData(),Column("id",Integer,primary_key=True),Column("score",Integer))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"score":10},{"id":2,"score":10},{"id":3,"score":9}]);yield c,t
    e.dispose()
def test_order(db):
    _,t=db
    with pytest.raises(ValueError):keyset_order([t.c.id],["bad"])
def test_position(db):
    _,t=db
    with pytest.raises(ValueError):keyset_position(keyset_order([t.c.id],["asc"]),[None])
def test_predicate(db):
    c,t=db;o=keyset_order([t.c.score,t.c.id],["desc","asc"])
    assert c.scalars(select(t.c.id).where(keyset_predicate(o,[10,1])).order_by(t.c.id)).all()==[2,3]
def test_sort(db):
    c,t=db;assert c.scalars(keyset_sort(select(t.c.id),keyset_order([t.c.id],["desc"]))).all()==[3,2,1]
def test_reverse(db):
    _,t=db;assert keyset_reverse(keyset_order([t.c.id],["asc"]))[0][1]=="desc"
def test_statement(db):
    c,t=db;assert len(c.execute(keyset_statement(select(t),[t.c.id],["asc"],limit=1)).all())==2
def test_row(db):
    _,t=db;assert keyset_row_position({"id":1},keyset_order([t.c.id],["asc"]))==(1,)
def test_page(db):
    c,t=db;assert keyset_read_page(c,select(t),[t.c.score,t.c.id],["desc","asc"],limit=1)["last"]==(10,1)
def test_unique(db):
    _,t=db
    with pytest.raises(ValueError):keyset_require_unique_order([t.c.score],["asc"],t.c.id)
def test_token(db):
    c,t=db;codec=CursorCodec(b"a"*32);p=keyset_token_page(c,select(t),[t.c.id],["asc"],codec,limit=1)
    assert codec.decode(p["continuation"])==[1]
