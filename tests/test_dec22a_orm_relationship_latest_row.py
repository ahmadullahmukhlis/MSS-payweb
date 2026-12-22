import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from pyweb.orm_relationship_latest_row import *
@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("children",MetaData(),Column("id",Integer,primary_key=True),Column("parent",Integer),Column("stamp",Integer))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"parent":1,"stamp":1},{"id":2,"parent":1,"stamp":1},{"id":3,"parent":2,"stamp":2}]);yield c,t
    e.dispose()
F=["id","parent","stamp"]
def test_policy(db):
    _,t=db
    with pytest.raises(ValueError):related_rank_policy(t,"parent","stamp","id",["id"])
def test_rank(db):
    _,t=db;assert "_relation_rank" in str(related_rank_statement(t,"parent","stamp","id",fields=F))
def test_top(db):
    c,t=db;assert [r.id for r in c.execute(related_top_statement(t,"parent","stamp","id",fields=F))]==[2,3]
def test_ids():assert related_parent_ids([1,1,2])==(1,2)
def test_rows(db):
    c,t=db;assert len(related_top_rows(c,t,"parent","stamp","id",[1],fields=F,n=2))==2
def test_groups(db):
    c,t=db;assert related_top_groups(c,t,"parent","stamp","id",[9],fields=F)=={9:()}
def test_latest(db):
    c,t=db;assert related_latest_map(c,t,"parent","stamp","id",[1],fields=F)[1]["id"]==2
def test_earliest(db):
    c,t=db;assert related_earliest_map(c,t,"parent","stamp","id",[1],fields=F)[1]["id"]==1
def test_auth(db):
    c,t=db
    with pytest.raises(PermissionError):related_authorized_groups(c,t,"parent","stamp","id",[1],actor=None,authorize=lambda *_:True,fields=F)
def test_missing():assert related_missing_parents({1:(),2:[{}]})==(1,)
