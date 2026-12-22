import pytest
from sqlalchemy import create_engine,Table,Column,Integer,String,MetaData
from pyweb.orm_relation_batch_fetch import *
@pytest.fixture
def setup():
    e=create_engine("sqlite://");t=Table("children",MetaData(),Column("id",Integer,primary_key=True),Column("parent",Integer),Column("name",String))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"parent":1,"name":"a"},{"id":2,"parent":1,"name":"b"}])
        yield c,t
    e.dispose()
def test_ids():assert relation_identities([1,1,2])==(1,2)
def test_projection(setup):
    c,t=setup
    with pytest.raises(ValueError):relation_projection(t,t.c.parent,["id"])
def test_rows(setup):
    c,t=setup
    with pytest.raises(ValueError):list(relation_projected_rows(c,t,t.c.parent,[1],columns=["parent","id"],max_rows=1))
def test_group(setup):
    c,t=setup;assert relation_counts(relation_grouped_rows(c,t,t.c.parent,[1,2],columns=["parent","id"]))=={1:2,2:0}
def test_auth(setup):
    c,t=setup
    with pytest.raises(PermissionError):relation_authorized_rows(c,t,t.c.parent,[1],actor=None,authorize=lambda *_:True,columns=["parent"])
def test_one():
    with pytest.raises(LookupError):relation_require_one({1:()})
def test_optional():assert relation_optional_one({1:()})=={1:None}
def test_counts():assert relation_counts({1:[{}]})=={1:1}
def test_transform():assert relation_transform_groups({1:[{"id":2}]},lambda r:r["id"])=={1:(2,)}
def test_coverage():
    with pytest.raises(LookupError):relation_require_coverage({1:()})
