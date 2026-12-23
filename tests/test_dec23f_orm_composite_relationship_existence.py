import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from pyweb.orm_relationship_existence_query import *
@pytest.fixture
def sample():
    e=create_engine("sqlite://");m=MetaData()
    parent=Table("parents",m,Column("org",Integer,primary_key=True),Column("id",Integer,primary_key=True))
    child=Table("children",m,Column("org",Integer),Column("pid",Integer),Column("amount",Integer))
    m.create_all(e)
    with e.begin() as c:
        c.execute(parent.insert(),[{"org":1,"id":1},{"org":2,"id":1}]);c.execute(child.insert(),[{"org":1,"pid":1,"amount":5}])
    with e.connect() as c: yield c,parent,child
    e.dispose()
def keys(sample):
    c,p,ch=sample
    return ch,[ch.c.org,ch.c.pid],[p.c.org,p.c.id]
def test_pairs(sample):
    assert len(relationship_key_pairs(*keys(sample)[1:]))==2
def test_exists(sample):
    c,p,ch=sample
    assert c.execute(select(p.c.org).where(relationship_composite_exists(*keys(sample)))).scalars().all()==[1]
def test_filter(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_filter(select(p.c.org),*keys(sample))).scalars().all()==[1]
def test_projection(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_projection(select(p.c.org),*keys(sample),label="present").order_by(p.c.org)).all()==[(1,True),(2,False)]
def test_missing(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_missing(select(p.c.org),*keys(sample))).scalars().all()==[2]
def test_specs(sample):
    assert "present" in relationship_existence_specs({"present":(*keys(sample),None)})
def test_all(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_all(select(p.c.org),{"yes":(*keys(sample),ch.c.amount>0)})).scalars().all()==[1]
def test_any(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_any(select(p.c.org),{"yes":(*keys(sample),ch.c.amount>0)})).scalars().all()==[1]
def test_flags(sample):
    c,p,ch=sample
    assert c.execute(relationship_composite_flags(select(p.c.org),{"yes":(*keys(sample),None)}).order_by(p.c.org)).all()==[(1,True),(2,False)]
def test_authorized(sample):
    with pytest.raises(PermissionError): relationship_authorized_flags(select(sample[1].c.org),{"yes":(*keys(sample),None)},actor="u",authorize=lambda *a:False)
