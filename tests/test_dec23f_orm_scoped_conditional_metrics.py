from pyweb.orm_query_conditional_aggregate import *
import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model,Query
class Dec23FOrmScopedConditionalMetrics(Model):
    __tablename__="dec23f_orm_scoped_conditional_metrics"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    category:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer,nullable=True)
@pytest.fixture
def query():
    engine=create_engine("sqlite://");Dec23FOrmScopedConditionalMetrics.__table__.create(engine)
    with Session(engine) as s,s.begin():
        s.add_all([Dec23FOrmScopedConditionalMetrics(id=i,category=c,amount=v) for i,c,v in [(1,"a",2),(2,"a",2),(3,"b",4),(4,"b",None)]])
        s.flush()
        yield Query(Dec23FOrmScopedConditionalMetrics,s)
    engine.dispose()

def test_conditional_scope(query):
    assert conditional_scope(query) is not None

def test_conditional_metric_statement(query):
    assert len(conditional_metric_statement(query,{"a":("count",None,Dec23FOrmScopedConditionalMetrics.id>0)}).selected_columns)==1

def test_conditional_metrics(query):
    assert conditional_metrics(query,{"a":("sum","amount",Dec23FOrmScopedConditionalMetrics.category=="a")})=={"a":4}

def test_conditional_sums(query):
    assert conditional_sums(query,"amount",{"a":Dec23FOrmScopedConditionalMetrics.category=="a"})=={"a":4}

def test_conditional_averages(query):
    assert conditional_averages(query,"amount",{"a":Dec23FOrmScopedConditionalMetrics.category=="a"})=={"a":2}

def test_conditional_non_null_counts(query):
    assert conditional_non_null_counts(query,"amount",{"b":Dec23FOrmScopedConditionalMetrics.category=="b"})=={"b":1}

def test_conditional_ranges(query):
    assert conditional_ranges(query,"amount",Dec23FOrmScopedConditionalMetrics.id>0)=={"min":2,"max":4}

def test_conditional_percentages(query):
    assert conditional_percentages(query,{"a":Dec23FOrmScopedConditionalMetrics.category=="a"})=={"a":.5}

def test_conditional_count_gate(query):
    assert conditional_count_gate(query,{"a":Dec23FOrmScopedConditionalMetrics.category=="a"},{"a":2})["ready"]

def test_conditional_authorized_metrics(query):
    assert conditional_authorized_metrics(query,{"a":("count",None,Dec23FOrmScopedConditionalMetrics.id>0)},actor="u",authorize=lambda *a:True)=={"a":4}
