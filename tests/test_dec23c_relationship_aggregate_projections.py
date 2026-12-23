from pyweb.orm_relationship_aggregate import *
from sqlalchemy import create_engine,Table,Column,Integer,MetaData
from sqlalchemy.orm import Session
import pytest
@pytest.fixture
def sample():
    e=create_engine("sqlite://");m=MetaData()
    p=Table("parent",m,Column("id",Integer,primary_key=True))
    c=Table("child",m,Column("pid",Integer),Column("amount",Integer))
    m.create_all(e)
    with e.begin() as conn:
        conn.execute(p.insert(),[{"id":1},{"id":2}]);conn.execute(c.insert(),[{"pid":1,"amount":2},{"pid":1,"amount":3}])
    with Session(e) as s: yield s,p,c
    e.dispose()

def test_relationship_count(sample):
    assert sample[0].execute(select(relationship_count(sample[2],sample[2].c.pid,sample[1].c.id)).select_from(sample[1])).scalars().all()==[2,0]

def test_relationship_distinct_count(sample):
    assert sample[0].execute(select(relationship_distinct_count(sample[2],sample[2].c.pid,sample[1].c.id,sample[2].c.amount)).select_from(sample[1])).scalars().all()==[2,0]

def test_relationship_sum_default(sample):
    assert sample[0].execute(select(relationship_sum_default(sample[2],sample[2].c.pid,sample[1].c.id,sample[2].c.amount)).select_from(sample[1])).scalars().all()==[5,0]

def test_relationship_aggregate_columns(sample):
    assert len(relationship_aggregate_columns(sample[2],sample[2].c.pid,sample[1].c.id,{"total":(sample[2].c.amount,"sum")}))==1

def test_relationship_has_at_least(sample):
    assert sample[0].execute(select(sample[1].c.id).where(relationship_has_at_least(sample[2],sample[2].c.pid,sample[1].c.id,2))).scalars().all()==[1]

def test_relationship_has_at_most(sample):
    assert sample[0].execute(select(sample[1].c.id).where(relationship_has_at_most(sample[2],sample[2].c.pid,sample[1].c.id,0))).scalars().all()==[2]

def test_relationship_count_between(sample):
    assert sample[0].execute(select(sample[1].c.id).where(relationship_count_between(sample[2],sample[2].c.pid,sample[1].c.id,1,3))).scalars().all()==[1]

def test_relationship_empty(sample):
    assert sample[0].execute(select(sample[1].c.id).where(relationship_empty(sample[2],sample[2].c.pid,sample[1].c.id))).scalars().all()==[2]

def test_relationship_aggregate_filter(sample):
    assert sample[0].execute(relationship_aggregate_filter(select(sample[1].c.id),sample[2],sample[2].c.pid,sample[1].c.id,sample[2].c.amount,"sum",5)).scalars().all()==[1]

def test_relationship_order_by_count(sample):
    assert sample[0].execute(relationship_order_by_count(select(sample[1].c.id),sample[2],sample[2].c.pid,sample[1].c.id,descending=False)).scalars().all()==[2,1]
