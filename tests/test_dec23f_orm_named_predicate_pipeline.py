import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model,Query
from pyweb.orm_query_tap import *
class Dec23FPredicateItem(Model):
    __tablename__="dec23f_predicate_items"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    category:Mapped[str]=mapped_column(String)
    tenant:Mapped[int]=mapped_column(Integer)
REG={"category":lambda m,v:m.category==v,"min_id":lambda m,v:m.id>=v}
@pytest.fixture
def query():
    e=create_engine("sqlite://");Dec23FPredicateItem.__table__.create(e)
    with Session(e) as s,s.begin():
        s.add_all([Dec23FPredicateItem(id=i,category=c,tenant=t) for i,c,t in [(1,"a",1),(2,"b",1),(3,"a",2)]]);s.flush()
        yield Query(Dec23FPredicateItem,s).where("tenant",1)
    e.dispose()
def test_registry():
    assert predicate_registry(REG)==REG
def test_selection():
    with pytest.raises(ValueError): predicate_selection(REG,{"unknown":1})
def test_predicates(query):
    assert len(query_predicates(query,REG,{"category":"a"}))==1
def test_all(query):
    assert [r.id for r in query_where_registry(query,REG,{"category":"a"}).get()]==[1]
def test_any(query):
    assert {r.id for r in query_where_registry_any(query,REG,{"category":"a","min_id":2}).get()}=={1,2}
def test_none(query):
    assert [r.id for r in query_where_registry_none(query,REG,{"category":"a"}).get()]==[2]
def test_authorized(query):
    with pytest.raises(PermissionError): query_where_registry_authorized(query,REG,{"category":"a"},actor="u",authorize=lambda *a:False)
def test_optional(query):
    assert query_where_registry_optional(query,REG,{}) is query
def test_compose(query):
    assert query_registry_compose(query,REG,[("all",{"min_id":1}),("none",{"category":"b"})]).count()==1
def test_report(query):
    assert query_registry_report(query,REG,{"category":"a"})=={"filters":("category",),"count":1}
