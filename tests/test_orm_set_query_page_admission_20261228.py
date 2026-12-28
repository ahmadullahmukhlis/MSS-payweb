import pytest
from sqlalchemy import select,create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace
from pyweb.orm_query_union_records import union_records,set_query_page,set_query_authorized,set_query_statement,set_query_count
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="set_records"
    __hidden__=("secret",)
    id:Mapped[int]=mapped_column(primary_key=True)
    score:Mapped[int|None]
    secret:Mapped[str]
@pytest.fixture
def q():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s,s.begin():
        s.add_all([Item(id=i,score=v,secret="private") for i,v in enumerate([2,None,1,2],1)])
        s.flush()
        def make(stmt=None):return SimpleNamespace(model=Item,session=s,_select=lambda:select(Item) if stmt is None else stmt)
        yield make
    engine.dispose()
def test_set_page_order_and_nulls(q):
    r=set_query_page([q(),q()],["id","score"],{"score":"asc"},size=2)
    assert r["data"]==[{"id":3,"score":1},{"id":1,"score":2}]
    assert r["total"]==4 and r["has_more"]
    assert [x["id"] for x in set_query_page([q(),q()],["id","score"],{"score":"asc"},page=2,size=2)["data"]]==[4,2]
def test_union_all_count_and_window(q):
    left=q(select(Item).order_by(Item.id).offset(1).limit(2))
    assert set_query_count([left,left],["id"],operation="union_all")==4
    assert union_records(left,left,"id")==[{"id":2},{"id":3}]
def test_authorization_snapshot(q):
    fields=["id"]
    queries=[q(),q()]
    def allow(actor,key):
        fields.append("score");queries.clear();return True
    assert all(set(row)=={"id"} for row in set_query_authorized(queries,fields,actor=1,authorize=allow))
def test_hidden_fields_denied_before_callback(q):
    with pytest.raises(ValueError):set_query_authorized([q(),q()],["secret"],actor=1,authorize=lambda *_:pytest.fail("callback"))
def test_fetch_order_retained_and_malformed_fields(q):
    stmt=set_query_statement([q(select(Item).order_by(Item.id.desc()).fetch(1)),q(select(Item).limit(0))],["id"])
    assert "ORDER BY" in str(stmt) and "FETCH FIRST" in str(stmt)
    with pytest.raises(ValueError):set_query_statement([q(),q()],[[]])
