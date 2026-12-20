import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String,select
from pyweb.orm_pivot_attribute_update import update_pivot

def test_update():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("pivot",m,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True),Column("role",String))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"parent":1,"child":2,"role":"member"},{"parent":2,"child":2,"role":"member"}])
        assert update_pivot(c,t,"parent","child",1,2,{"role":"owner"},allowed={"role"})==1
        assert c.execute(select(t.c.role).where(t.c.parent==1)).scalar_one()=="owner"
        assert c.execute(select(t.c.role).where(t.c.parent==2)).scalar_one()=="member"
        assert update_pivot(c,t,"parent","child",3,2,{"role":"owner"},allowed={"role"})==0
        with pytest.raises(ValueError): update_pivot(c,t,"parent","child",1,2,{"parent":3},allowed={"parent"})
        with pytest.raises(ValueError): update_pivot(c,t,"parent","child",1,2,{"role":"owner"},allowed=set())
