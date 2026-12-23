from pyweb.orm_query_union_records import *
from sqlalchemy import create_engine,select,Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String)
class Q:
    model=Item
    def __init__(self,s,ids): self.session=s;self.ids=ids
    def _select(self): return select(Item).where(Item.id.in_(self.ids))
@pytest.fixture
def queries():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Item(id=1,name="a"),Item(id=2,name="b"),Item(id=3,name="c")]);s.flush()
        yield Q(s,[1,2]),Q(s,[2,3])
    e.dispose()

def test_set_query_statement(queries):
    assert set_query_statement(queries,["id"]) is not None

def test_set_query_records(queries):
    assert len(set_query_records(queries,["id"]))==3

def test_intersect_records(queries):
    assert intersect_records(*queries,"id")==[{"id":2}]

def test_except_records(queries):
    assert except_records(*queries,"id")==[{"id":1}]

def test_set_query_count(queries):
    assert set_query_count(queries,["id"])==3

def test_set_query_exists(queries):
    assert set_query_exists(queries,["id"])

def test_set_query_ordered(queries):
    assert set_query_ordered(queries,["id"],{"id":"desc"})[0]=={"id":3}

def test_set_query_values(queries):
    assert set(set_query_values(queries,"id"))=={1,2,3}

def test_set_query_authorized(queries):
    assert len(set_query_authorized(queries,["id"],actor="u",authorize=lambda a,f:True))==3

def test_set_query_overlap(queries):
    assert set_query_overlap(*queries,"id")=={"union":3,"intersection":1,"ratio":1/3}
