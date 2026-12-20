import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_pivot_attach_rows import attach_rows

def test_attach():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("pivot",m,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True))
    m.create_all(e)
    with e.begin() as c:
        assert attach_rows(c,t,"parent","child",1,[2,2,3])==2
        assert set(c.execute(select(t)).all())=={(1,2),(1,3)}
        assert attach_rows(c,t,"parent","child",1,[])==0
        with pytest.raises(ValueError): attach_rows(c,t,"parent","child",None,[2])
        with pytest.raises(ValueError): attach_rows(c,t,"parent","child",1,[None])
