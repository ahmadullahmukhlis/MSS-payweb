from pyweb.orm_query_distinct_count import *
import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model,Query
class Dec23FOrmDistinctFrequencyQueries(Model):
    __tablename__="dec23f_orm_distinct_frequency_queries"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    category:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer,nullable=True)
@pytest.fixture
def query():
    engine=create_engine("sqlite://");Dec23FOrmDistinctFrequencyQueries.__table__.create(engine)
    with Session(engine) as s,s.begin():
        s.add_all([Dec23FOrmDistinctFrequencyQueries(id=i,category=c,amount=v) for i,c,v in [(1,"a",2),(2,"a",2),(3,"b",4),(4,"b",None)]])
        s.flush()
        yield Query(Dec23FOrmDistinctFrequencyQueries,s)
    engine.dispose()

def test_distinct_fields(query):
    assert distinct_fields(query,["category"])==("category",)

def test_distinct_frequency_statement(query):
    assert len(distinct_frequency_statement(query,["category"])[1])==1

def test_distinct_frequencies(query):
    assert distinct_frequencies(query,["category"])==({"values":("a",),"count":2},{"values":("b",),"count":2})

def test_duplicate_groups(query):
    assert len(duplicate_groups(query,["amount"]))==1

def test_distinct_has_duplicates(query):
    assert distinct_has_duplicates(query,["amount"])

def test_distinct_require_unique(query):
    assert distinct_require_unique(query,["id"])

def test_distinct_frequency_total(query):
    assert distinct_frequency_total(query,["amount"])==3

def test_distinct_most_common(query):
    assert distinct_most_common(query,["amount"],limit=1)[0]["values"]==(2,)

def test_distinct_singletons(query):
    assert distinct_singletons(query,["amount"])==((4,),)

def test_distinct_authorized_frequencies(query):
    assert len(distinct_authorized_frequencies(query,["category"],actor="u",authorize=lambda *a:True))==2
