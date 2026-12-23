from pyweb.orm_query_scalar_subquery import *
from sqlalchemy import create_engine,select,Integer
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
class Q:
    model=Item
    def __init__(self,s): self.session=s
    def _select(self): return select(Item).where(Item.id==1)
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add(Item(id=1));s.flush();yield Q(s)
    e.dispose()

def test_scalar_visible_fields(q):
    assert scalar_visible_fields(q)==("id",)

def test_scalar_checked(q):
    assert q.session.scalar(select(scalar_checked(q,"id")))==1

def test_scalar_value(q):
    assert scalar_value(q,"id")==1

def test_scalar_default(q):
    assert q.session.scalar(select(scalar_default(q,"id",0)))==1

def test_scalar_compare(q):
    assert q.session.scalar(select(scalar_compare(q,"id","eq",1)))

def test_scalar_is_null(q):
    assert not q.session.scalar(select(scalar_is_null(q,"id")))

def test_scalar_projection(q):
    assert q.session.execute(scalar_projection(select(1),q,{"item":"id"})).one().item==1

def test_scalar_authorized(q):
    assert q.session.scalar(select(scalar_authorized(q,"id",actor="u",authorize=lambda *a:True)))==1

def test_scalar_aggregate(q):
    assert q.session.scalar(select(scalar_aggregate(q,"id","sum")))==1

def test_scalar_require_one(q):
    assert scalar_require_one(q,"id")==1
