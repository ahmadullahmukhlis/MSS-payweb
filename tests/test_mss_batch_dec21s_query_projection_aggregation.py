from pyweb import database_query_projection_budget as m
from sqlalchemy import create_engine,select,Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='projection_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer)
class Q:
    model=Item
    def __init__(self,session): self.session=session
    def _select(self): return select(Item).order_by(Item.id)
@pytest.fixture
def q():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=1,group='a',amount=10),Item(id=2,group='a',amount=None),Item(id=3,group='b',amount=20)]);session.flush()
        yield Q(session)
    engine.dispose()

def test_project_count(q):
    assert m.project_count(q,['id'])==3

def test_project_null_count(q):
    assert m.project_null_count(q,'amount')==1

def test_project_nonnull_count(q):
    assert m.project_nonnull_count(q,'amount')==2

def test_project_median(q):
    assert m.project_median(q,'amount')==15

def test_project_group_counts(q):
    assert m.project_group_counts(q,'group')=={'a':2,'b':1}

def test_project_group_sum(q):
    assert m.project_group_sum(q,'group','amount')=={'a':10,'b':20}

def test_project_group_average(q):
    assert m.project_group_average(q,'group','amount')=={'a':10,'b':20}

def test_project_unique_rows(q):
    assert m.project_unique_rows(q,['group'])==[{'group':'a'},{'group':'b'}]

def test_project_require_unique(q):
    assert m.project_require_unique(q,['id'])==((1,),(2,),(3,))

def test_project_partition_nulls(q):
    assert m.project_partition_nulls(q,'amount')=={'nonnull':(10,20),'null_count':1}

def test_limits(q):
    with pytest.raises(ValueError): m.project_count(q,['id'],max_rows=1)
    with pytest.raises(ValueError): m.project_require_unique(q,['group'])
