import pytest
from sqlalchemy import create_engine,Integer,String,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.database_projection_cardinality import checked_projection,exactly_one,zero_or_one,CardinalityError
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    name: Mapped[str]=mapped_column(String)
class Query:
    model=User
    def __init__(self,session,ids): self.session=session; self.ids=ids
    def _select(self): return select(User).where(User.id.in_(self.ids)).order_by(User.id)
@pytest.fixture
def query():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([User(id=1,name='A'),User(id=2,name='B')]); session.commit()
        yield lambda *ids: Query(session,ids)
    engine.dispose()

def test_exactly_one(query):
    assert exactly_one(query(1),['name'])=={'name':'A'}

def test_missing_one(query):
    with pytest.raises(CardinalityError): exactly_one(query(3),['name'])

def test_excess_one(query):
    with pytest.raises(ValueError): exactly_one(query(1,2),['name'])

def test_optional_empty(query):
    assert zero_or_one(query(3),['name']) is None

def test_optional_present(query):
    assert zero_or_one(query(2),['id'])=={'id':2}

def test_minimum(query):
    with pytest.raises(CardinalityError): checked_projection(query(1),['id'],minimum=2)

def test_maximum(query):
    with pytest.raises(ValueError): checked_projection(query(1,2),['id'],maximum=1)

def test_stable_rows(query):
    assert checked_projection(query(1,2),['id','name'],minimum=2,maximum=2)==[{'id':1,'name':'A'},{'id':2,'name':'B'}]

def test_invalid_limits(query):
    with pytest.raises(ValueError): checked_projection(query(1),['id'],minimum=2,maximum=1)

def test_invalid_column(query):
    with pytest.raises(ValueError): exactly_one(query(1),['missing'])
