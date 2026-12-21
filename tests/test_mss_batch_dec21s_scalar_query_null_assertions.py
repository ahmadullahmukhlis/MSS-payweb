from pyweb import database_query_scalar_null_contract as m
from sqlalchemy import create_engine,select,Integer
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='scalar_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int|None]=mapped_column(Integer)
class Q:
    model=Item
    def __init__(self,session,id): self.session=session;self.id=id
    def _select(self): return select(Item).where(Item.id==self.id)
@pytest.fixture
def q():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=1,amount=None),Item(id=2,amount=0)]);session.flush()
        yield lambda id:Q(session,id)
    engine.dispose()

def test_scalar_is_missing(q):
    assert m.scalar_is_missing(q(3),'amount')

def test_scalar_has_value(q):
    assert m.scalar_has_value(q(2),'amount')

def test_assert_scalar_missing(q):
    assert m.assert_scalar_missing(q(3),'amount')

def test_assert_scalar_null(q):
    assert m.assert_scalar_null(q(1),'amount')

def test_assert_scalar_equals(q):
    assert m.assert_scalar_equals(q(2),'amount',0)

def test_scalar_require_state(q):
    assert m.scalar_require_state(q(1),'amount','null')=={'found':True,'value':None}

def test_scalar_map_nonnull(q):
    assert m.scalar_map_nonnull(q(2),'amount',lambda v:v+1)==1

def test_scalar_or_else(q):
    assert m.scalar_or_else(q(3),'amount',lambda:5)==5

def test_scalar_compare(q):
    assert m.scalar_compare(q(1),'amount',lambda v:v is None)

def test_scalar_batch_report(q):
    assert [r['state'] for r in m.scalar_batch_report([q(1),q(2),q(3)],'amount')]==['null','value','missing']

def test_missing_is_not_null(q):
    with pytest.raises(AssertionError): m.assert_scalar_null(q(3),'amount')
