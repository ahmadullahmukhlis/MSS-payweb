from pyweb.orm_query_aggregate_columns import *
import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
@pytest.fixture
def sample():
    e=create_engine("sqlite://")
    with Session(e) as s:
        q=union_all(select(literal("a").label("group"),literal(2).label("n")),select(literal("a").label("group"),literal(3).label("n")),select(literal("b").label("group"),literal(4).label("n")))
        yield s,select(q.subquery())
    e.dispose()

def test_aggregate_distinct_count(sample):
    assert sample[0].scalar(aggregate_distinct_count(sample[1],"group"))==2

def test_aggregate_row_count(sample):
    assert sample[0].scalar(aggregate_row_count(sample[1]))==3

def test_aggregate_grouped(sample):
    assert len(sample[0].execute(aggregate_grouped(sample[1],["group"],{"total":("n","sum")})).all())==2

def test_aggregate_grouped_rows(sample):
    assert sum(r["total"] for r in aggregate_grouped_rows(*sample,["group"],{"total":("n","sum")}))==9

def test_aggregate_summary(sample):
    assert aggregate_summary(*sample,{"total":("n","sum")})=={"total":9}

def test_aggregate_null_counts(sample):
    assert dict(sample[0].execute(aggregate_null_counts(sample[1],["n"])).mappings().one())=={"n":0}

def test_aggregate_group_counts(sample):
    assert sum(row.count for row in sample[0].execute(aggregate_group_counts(sample[1],["group"])))==3

def test_aggregate_minmax(sample):
    assert dict(sample[0].execute(aggregate_minmax(sample[1],"n")).mappings().one())=={"minimum":2,"maximum":4}

def test_aggregate_nonnull_fraction(sample):
    assert aggregate_nonnull_fraction(*sample,"n")==1

def test_aggregate_group_threshold(sample):
    assert len(sample[0].execute(aggregate_group_threshold(sample[1],["group"],{"total":("n","sum")},"total",5)).all())==1
