import pytest
from sqlalchemy import MetaData,Table,Column,Integer,create_engine,select
from pyweb.orm_relationship_existence_query import relationship_exists
def test_exists():
    m=MetaData()
    p=Table("parents",m,Column("id",Integer,primary_key=True))
    c=Table("children",m,Column("id",Integer,primary_key=True),Column("parent_id",Integer))
    e=create_engine("sqlite://")
    m.create_all(e)
    with e.begin() as db:
        db.execute(p.insert(),[{"id":1},{"id":2}])
        db.execute(c.insert(),[{"id":1,"parent_id":1}])
        run=lambda **kw:db.execute(select(p.c.id).where(relationship_exists(c,c.c.parent_id,p.c.id,**kw))).scalars().all()
        assert run()==[1]
        assert run(negate=True)==[2]
        assert run(predicate=c.c.id>1)==[]
        assert run(predicate=c.c.id>1,negate=True)==[1,2]
        with pytest.raises(ValueError): run(negate=1)
