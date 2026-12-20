import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_keyset_query import apply_keyset
def test_keyset():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True),Column("rank",Integer,nullable=False))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"rank":1},{"id":2,"rank":1},{"id":3,"rank":2}])
        cols=[t.c.rank,t.c.id]
        assert [r.id for r in c.execute(apply_keyset(select(t),cols,[1,1]))]==[2,3]
        assert [r.id for r in c.execute(apply_keyset(select(t),cols,[2,3],descending=True))]==[2,1]
        assert [r.id for r in c.execute(apply_keyset(select(t),cols,[1,1],limit=1))]==[2]
        with pytest.raises(ValueError): apply_keyset(select(t),cols,[1])
        with pytest.raises(ValueError): apply_keyset(select(t),cols,[1,None])
