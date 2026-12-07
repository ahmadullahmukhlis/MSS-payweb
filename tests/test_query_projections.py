import pytest
from pyweb.query_projections import *
from pyweb import Database,Model
from sqlalchemy.orm import Mapped,mapped_column
class ProjectionRow(Model):
    __tablename__="test_projection_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    kind:Mapped[str]
    amount:Mapped[int]
@pytest.fixture
def q():
    db=Database("sqlite://")
    ProjectionRow.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            ProjectionRow.create(s,id=1,kind="a",amount=10)
            ProjectionRow.create(s,id=2,kind="a",amount=20)
            yield ProjectionRow.query(s)
    finally:db.engine.dispose()

def test_project(q):
    assert project(q.order_by('id'),'id')==[{'id':1},{'id':2}]

def test_pairs(q):
    assert pairs(q.order_by('id'),'id','amount')==[(1,10),(2,20)]

def test_keyed_values(q):
    assert keyed_values(q,'id','amount')=={1:10,2:20}

def test_grouped_count(q):
    assert dict(grouped_count(q,'kind'))=={'a':2}

def test_grouped_sum(q):
    assert dict(grouped_sum(q,'kind','amount'))=={'a':30}

def test_grouped_avg(q):
    assert dict(grouped_avg(q,'kind','amount'))=={'a':15}

def test_grouped_min(q):
    assert dict(grouped_min(q,'kind','amount'))=={'a':10}

def test_grouped_max(q):
    assert dict(grouped_max(q,'kind','amount'))=={'a':20}

def test_distinct_count(q):
    assert distinct_count(q,'kind')==1

def test_null_count(q):
    assert null_count(q,'amount')==0

def test_nonnull_count(q):
    assert nonnull_count(q,'amount')==2

def test_column_range(q):
    assert column_range(q,'amount')==(10,20)
