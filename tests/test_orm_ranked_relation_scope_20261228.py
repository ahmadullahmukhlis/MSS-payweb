import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from pyweb.orm_relationship_latest_row import related_latest_map,related_earliest_map,related_top_groups,related_parent_ids,related_authorized_groups,related_rank_policy
@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("child",MetaData(),Column("id",Integer,primary_key=True),Column("parent",Integer),Column("stamp",Integer),Column("tie",Integer))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"parent":1,"stamp":5,"tie":1},{"id":2,"parent":1,"stamp":5,"tie":1},{"id":3,"parent":1,"stamp":None,"tie":1}])
        yield c,t
    e.dispose()
def test_stable_latest_with_primary_key_tie(db):
    c,t=db
    assert related_latest_map(c,t,"parent","stamp","tie",[1,2],fields=["parent","id"])=={1:{"parent":1,"id":2},2:None}
def test_earliest_nulls_last(db):
    c,t=db
    assert related_earliest_map(c,t,"parent","stamp","tie",[1],fields=["parent","id"])[1]["id"]==1
    rows=related_top_groups(c,t,"parent","stamp","tie",[1],fields=["parent","id"],n=3,descending=False)
    assert [r["id"] for r in rows[1]]==[1,2,3]
def test_invalid_parents():
    for values in (None,{},[[]]):
        with pytest.raises(ValueError):related_parent_ids(values)
def test_invalid_projection(db):
    _,t=db
    with pytest.raises(ValueError):related_rank_policy(t,"parent","stamp","tie",["parent",[]])
def test_authorization_snapshot(db):
    c,t=db
    fields=["parent","id"]
    def allow(*args):fields.append("stamp");return True
    rows=related_authorized_groups(c,t,"parent","stamp","tie",[1],actor=1,authorize=allow,fields=fields)
    assert set(rows[1][0])=={"parent","id"}
