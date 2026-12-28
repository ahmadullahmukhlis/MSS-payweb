import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData
from pyweb import orm_relation_batch_fetch as m

@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("children",MetaData(),Column("id",Integer,primary_key=True),Column("parent",Integer),Column("score",Integer))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":i,"parent":p,"score":s} for i,p,s in [(1,1,2),(2,1,4),(3,1,4),(4,2,1),(5,2,9)]])
        yield c,t
    e.dispose()

def test_per_parent_sql_limit_and_tie_break(db):
    c,t=db
    groups=m.relation_top_per_parent(c,t,t.c.parent,[1,2,3],columns=["parent","id"],order_fields=["score"],per_parent=1,batch_size=1)
    assert groups=={1:({"parent":1,"id":3},),2:({"parent":2,"id":5},),3:()}

def test_ascending_order(db):
    c,t=db
    result=m.relation_top_per_parent(c,t,t.c.parent,[1,2],columns=["parent","id"],order_fields=["score"],per_parent=2,descending=False)
    assert tuple(r["id"] for r in result[1])==(1,2)

def test_total_budget(db):
    c,t=db
    with pytest.raises(ValueError):m.relation_top_per_parent(c,t,t.c.parent,[1,2],columns=["parent","id"],order_fields=["score"],max_rows=1)

def test_large_parent_selection_supported(db):
    c,t=db
    groups=m.related_projected_groups(c,t,t.c.parent,list(range(1,1002)),["id","parent"],maximum=1100)
    assert len(groups)==1001 and groups[1001]==()

def test_malformed_inventories(db):
    c,t=db
    for values in (None,{"a":1},[[]]):
        with pytest.raises(ValueError):m.relation_identities(values)
    with pytest.raises(ValueError):m.relation_projection(t,t.c.parent,[[]])
