from pyweb.orm_scoped_grouped_aggregation import *
import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model,Query
class Dec23FOrmMultidimensionalGroupedSummary(Model):
    __tablename__="dec23f_orm_multidimensional_grouped_summary"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    category:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer,nullable=True)
@pytest.fixture
def query():
    engine=create_engine("sqlite://");Dec23FOrmMultidimensionalGroupedSummary.__table__.create(engine)
    with Session(engine) as s,s.begin():
        s.add_all([Dec23FOrmMultidimensionalGroupedSummary(id=i,category=c,amount=v) for i,c,v in [(1,"a",2),(2,"a",2),(3,"b",4),(4,"b",None)]])
        s.flush()
        yield Query(Dec23FOrmMultidimensionalGroupedSummary,s)
    engine.dispose()

def test_grouped_fields(query):
    assert grouped_fields(query,["category"],"amount")==("category",)

def test_grouped_base(query):
    assert len(grouped_base(query,["category"],"amount")[1])==1

def test_grouped_statistics(query):
    assert grouped_statistics(query,["category"],"amount")[0]["sum"]==4

def test_grouped_null_counts(query):
    assert grouped_null_counts(query,["category"],"amount")[1]["null_count"]==1

def test_grouped_average(query):
    assert grouped_average(query,["category"],"amount")[0]["average"]==2

def test_grouped_sum_range(query):
    assert len(grouped_sum_range(query,["category"],"amount",4,4))==2

def test_grouped_top_sum(query):
    assert grouped_top_sum(query,["category"],"amount",limit=1)[0]["sum"]==4

def test_grouped_count_inventory(query):
    assert grouped_count_inventory(query,["category"],"amount")==2

def test_grouped_require_budget(query):
    assert grouped_require_budget(query,["category"],"amount")==2

def test_grouped_authorized_statistics(query):
    assert len(grouped_authorized_statistics(query,["category"],"amount",actor="u",authorize=lambda *a:True))==2
