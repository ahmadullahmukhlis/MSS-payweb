import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class Pair1401(Model):
    __tablename__="pair_1401"
    id:Mapped[int]=mapped_column(primary_key=True)
    a:Mapped[str|None]
    b:Mapped[str|None]

@pytest.fixture
def query():
    engine=create_engine("sqlite://")
    Pair1401.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Pair1401(id=1,a=None,b=None),Pair1401(id=2,a="x",b=None),Pair1401(id=3,a="x",b="y"),Pair1401(id=4,a="x",b="y")])
        session.flush()
        yield Pair1401.query(session).order_by("id")
    engine.dispose()

def test_null_all(query):assert query.where_null_all(["a","b"]).pluck("id")==[1]

def test_null_any(query):assert query.where_null_any(["a","b"]).pluck("id")==[1,2]

def test_not_null_all(query):assert query.where_not_null_all(["a","b"]).pluck("id")==[3,4]

def test_tuples(query):assert query.where_key(3).pluck_tuples(["a","b"])==[("x","y")]

def test_distinct_rows(query):
    assert {tuple(row.values()) for row in query.distinct_rows(["a","b"])}=={(None,None),("x",None),("x","y")}
    with pytest.raises(ValueError):query.distinct_rows(["a","a"])
