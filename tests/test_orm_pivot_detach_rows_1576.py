import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_pivot_detach_rows import detach_rows

def test_detach():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("pivot",m,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"parent":1,"child":2},{"parent":1,"child":3},{"parent":2,"child":2}])
        assert detach_rows(c,t,"parent","child",1,[2,2])==1
        assert set(c.execute(select(t)).all())=={(1,3),(2,2)}
        assert detach_rows(c,t,"parent","child",1,[])==0
        with pytest.raises(ValueError): detach_rows(c,t,"parent","child",None,[2])
        with pytest.raises(ValueError): detach_rows(c,t,"parent","child",1,[None])
