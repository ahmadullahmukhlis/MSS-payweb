import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class Item1389(Model):
    __tablename__="item_1389"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str|None]

@pytest.fixture
def query():
    engine=create_engine("sqlite://")
    Item1389.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Item1389(id=1,name="a%"),Item1389(id=2,name="ba"),Item1389(id=3,name=None)])
        session.flush()
        yield Item1389.query(session)
    engine.dispose()

def test_negative_prefix(query):assert query.where_not_starts_with("name","a").pluck("id")==[2]

def test_negative_suffix(query):assert query.where_not_ends_with("name","%").pluck("id")==[2]

def test_not_equal(query):assert query.where_not_equal("name",None).order_by("id").pluck("id")==[1,2]

def test_projection(query):assert query.where_key(1).pluck_rows(["id","name"])==[{"id":1,"name":"a%"}]

def test_null_ordering(query):assert query.order_by_nulls("name",nulls_first=True).pluck("id")==[3,1,2]
