from pyweb.database import Query
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class AggregateRecord(Model):
    __tablename__='dec21c_aggregate_records'
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
    amount:Mapped[int|None]

@pytest.fixture
def query():
    db=Database('sqlite://')
    AggregateRecord.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([AggregateRecord(id=1,category='a',amount=10),AggregateRecord(id=2,category='a',amount=20),AggregateRecord(id=3,category='b',amount=None)])
        session.flush()
        yield AggregateRecord.query(session)
    db.engine.dispose()

def test_sum(query):
    assert query.sum('amount')==30

def test_average(query):
    assert query.average('amount')==15

def test_minimum(query):
    assert query.minimum('amount')==10

def test_maximum(query):
    assert query.maximum('amount')==20

def test_count_non_null(query):
    assert query.count_non_null('amount')==2

def test_count_distinct(query):
    assert query.count_distinct('category')==2

def test_count_null(query):
    assert query.count_null('amount')==1

def test_group_count(query):
    assert query.group_count('category')=={'a':2,'b':1}

def test_group_aggregate(query):
    assert query.group_aggregate('category','amount','sum')=={'a':30,'b':None}

def test_aggregate_many(query):
    assert query.aggregate_many({'total':('amount','sum'),'categories':('category','count_distinct')})=={'total':30,'categories':2}
