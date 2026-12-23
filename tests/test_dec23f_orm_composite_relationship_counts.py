import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from pyweb.orm_relationship_count_query import *
@pytest.fixture
def sample():
    e=create_engine("sqlite://");m=MetaData()
    p=Table("parents",m,Column("org",Integer,primary_key=True),Column("id",Integer,primary_key=True))
    ch=Table("children",m,Column("org",Integer),Column("pid",Integer),Column("amount",Integer))
    m.create_all(e)
    with e.begin() as c:
        c.execute(p.insert(),[{"org":1,"id":1},{"org":2,"id":1}]);c.execute(ch.insert(),[{"org":1,"pid":1,"amount":5}]*2)
    with e.connect() as c: yield c,p,ch
    e.dispose()
def keys(sample):
    c,p,ch=sample
    return ch,[ch.c.org,ch.c.pid],[p.c.org,p.c.id]
def test_count(sample):
    c,p,ch=sample
    assert c.execute(select(p.c.org,composite_relationship_count(*keys(sample))).order_by(p.c.org)).all()==[(1,2),(2,0)]
def test_threshold():
    with pytest.raises(ValueError): composite_count_threshold(None,"bad",1)
def test_filter(sample):
    c,p,ch=sample
    assert c.execute(composite_count_filter(select(p.c.org),*keys(sample),value=2)).scalars().all()==[1]
def test_between(sample):
    c,p,ch=sample
    assert c.execute(composite_count_between(select(p.c.org),*keys(sample),0,0)).scalars().all()==[2]
def test_projection(sample):
    c,p,ch=sample
    assert c.execute(composite_count_projection(select(p.c.org),*keys(sample),label="n",distinct=ch.c.amount).order_by(p.c.org)).all()==[(1,1),(2,0)]
def test_order(sample):
    c,p,ch=sample
    assert c.execute(composite_count_order(select(p.c.org),*keys(sample),descending=False)).scalars().all()==[2,1]
def test_registry(sample):
    assert "n" in composite_count_registry({"n":(*keys(sample),None)})
def test_multi_projection(sample):
    c,p,ch=sample
    assert c.execute(composite_counts_projection(select(p.c.org),{"n":(*keys(sample),None)}).order_by(p.c.org)).all()==[(1,2),(2,0)]
def test_multi_filter(sample):
    c,p,ch=sample
    assert c.execute(composite_counts_filter(select(p.c.org),{"n":(*keys(sample),None)},{"n":("eq",2)})).scalars().all()==[1]
def test_authorized(sample):
    with pytest.raises(PermissionError): composite_counts_authorized(select(sample[1].c.org),{"n":(*keys(sample),None)},actor="u",authorize=lambda *a:False)
