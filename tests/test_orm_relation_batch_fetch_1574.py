import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from pyweb.orm_relation_batch_fetch import fetch_related
def test_fetch():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("children",m,Column("id",Integer,primary_key=True),Column("pid",Integer))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"pid":1},{"id":2,"pid":2}])
        assert {r["id"] for r in fetch_related(c,t,t.c.pid,[1,2],batch_size=1)}=={1,2}
        assert len(list(fetch_related(c,t,t.c.pid,[1,1])))==1
        assert list(fetch_related(c,t,t.c.pid,[]))==[]
        with pytest.raises(ValueError): list(fetch_related(c,t,t.c.pid,[None]))
        with pytest.raises(ValueError): list(fetch_related(c,t,t.c.pid,[1],batch_size=0))
