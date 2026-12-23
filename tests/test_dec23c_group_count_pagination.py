from pyweb.orm_query_group_counts import *
from sqlalchemy import create_engine,literal,union_all
from sqlalchemy.orm import Session
import pytest
@pytest.fixture
def sample():
    e=create_engine("sqlite://")
    with Session(e) as s:
        sub=union_all(select(literal("a").label("g")),select(literal("a").label("g")),select(literal("b").label("g"))).subquery()
        yield s,select(sub)
    e.dispose()

def test_group_count_rows(sample):
    assert len(group_count_rows(*sample,["g"]))==2

def test_group_count_total(sample):
    assert group_count_total(*sample,["g"])==2

def test_group_count_sum(sample):
    assert group_count_sum(*sample,["g"])==3

def test_group_count_ordered(sample):
    assert sample[0].execute(group_count_ordered(sample[1],["g"])).first().g=="a"

def test_group_count_page(sample):
    assert group_count_page(*sample,["g"],limit=1)["more"]

def test_group_count_between(sample):
    assert sample[0].execute(group_count_between(sample[1],["g"],1,1)).one().g=="b"

def test_group_count_distinct(sample):
    assert sample[0].execute(group_count_distinct(sample[1],["g"],"g")).first().row_count==1

def test_group_count_share(sample):
    assert sum(r["share"] for r in group_count_share(*sample,["g"]))==1

def test_group_count_require_unique(sample):
    assert group_count_require_unique(sample[0],sample[1].distinct(),["g"])

def test_group_count_summary(sample):
    assert group_count_summary(*sample,["g"])=={"groups":2,"rows":3,"minimum":1,"maximum":2}
