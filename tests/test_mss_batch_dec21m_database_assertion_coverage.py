from pyweb.testing_database_assertions import DatabaseAssertions
from sqlalchemy import create_engine, String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
import pytest

class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='items'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer)

@pytest.fixture
def a():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=1,name='a',amount=10),Item(id=2,name='b',amount=None),Item(id=3,name='b',amount=20)]);session.flush()
        yield DatabaseAssertions(session,Item)
    engine.dispose()

def test_assert_exists_once(a):
    assert a.assert_exists_once({'id':1}) is a

def test_assert_count_between(a):
    assert a.assert_count_between(1,2,{'name':'b'}) is a

def test_assert_null_count(a):
    assert a.assert_null_count('amount',1) is a

def test_assert_nonnull_count(a):
    assert a.assert_nonnull_count('amount',2) is a

def test_assert_all_null(a):
    assert a.assert_all_null('amount',{'id':2}) is a

def test_assert_all_between(a):
    assert a.assert_all_between('amount',1,20,{'id':1}) is a

def test_assert_has_values(a):
    assert a.assert_has_values('amount',[None,10,20]) is a

def test_assert_distinct_values(a):
    assert a.assert_distinct_values('name',['a','b']) is a

def test_assert_row(a):
    assert a.assert_row({'id':1},{'name':'a','amount':10}) is a

def test_assert_composite_unique(a):
    assert a.assert_composite_unique(['name','amount']) is a

def test_assertions_fail(a):
    with pytest.raises(AssertionError): a.assert_exists_once({'name':'b'})
    with pytest.raises(AssertionError): a.assert_composite_unique(['name'])
    with pytest.raises(AssertionError): a.assert_all_between('amount',0,100)
