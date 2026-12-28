import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace
from pyweb import orm_query_distinct_count as m
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="distinct_frequency_admission"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str|None]
    secret:Mapped[str]

@pytest.fixture
def query():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add_all([Item(id=i,category=v,secret="x") for i,v in enumerate(["a","a","b",None],1)]);s.flush()
        yield SimpleNamespace(model=Item,session=s,_select=lambda:select(Item).order_by(Item.id))
    engine.dispose()

def test_hidden_fields_rejected(query):
    with pytest.raises(ValueError):m.distinct_count(query,"secret")
    with pytest.raises(ValueError):m.distinct_frequencies(query,["secret"])

def test_scope_keeps_fetch_order(query):
    query._select=lambda:select(Item).order_by(Item.id).fetch(2)
    stmt,_=m.distinct_frequency_statement(query,["category"])
    assert "ORDER BY" in str(stmt) and "FETCH FIRST" in str(stmt)

def test_portable_null_order(query):
    assert m.distinct_frequencies(query,["category"],include_null=True)==({"values":("a",),"count":2},{"values":("b",),"count":1},{"values":(None,),"count":1})

def test_paginated_frequencies(query):
    assert m.distinct_frequency_page(query,["category"],include_null=True,per_page=1)["has_next"]
    assert m.distinct_frequency_page(query,["category"],include_null=True,page=2,per_page=1)["data"]==({"values":("b",),"count":1},)
    assert m.distinct_frequency_page(query,["category"],minimum=2)["total"]==1
    with pytest.raises(ValueError):m.distinct_frequency_page(query,["category"],page=1000002)

def test_authorized_coverage(query):
    with pytest.raises(PermissionError):m.distinct_authorized_coverage(query,["category"],actor=1,authorize=lambda *_:False)
    assert m.distinct_authorized_coverage(query,["category"],actor=1,authorize=lambda *_:True)["duplicate_rows"]==1
