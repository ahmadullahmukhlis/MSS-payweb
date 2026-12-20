from sqlalchemy import MetaData,Table,Column,Integer,create_engine,select
from pyweb.orm_relationship_count_query import relationship_count
def test_counts():
    m=MetaData()
    p=Table("parents",m,Column("id",Integer,primary_key=True))
    c=Table("children",m,Column("id",Integer,primary_key=True),Column("parent_id",Integer))
    e=create_engine("sqlite://")
    m.create_all(e)
    with e.begin() as db:
        db.execute(p.insert(),[{"id":1},{"id":2},{"id":3}])
        db.execute(c.insert(),[{"id":1,"parent_id":1},{"id":2,"parent_id":1},{"id":3,"parent_id":2}])
        q=select(p.c.id,relationship_count(c,c.c.parent_id,p.c.id)).order_by(p.c.id)
        rows=db.execute(q).all()
        assert rows==[(1,2),(2,1),(3,0)]
        assert rows[0][1]==2
        assert rows[2][1]==0
        assert db.execute(select(p.c.id,relationship_count(c,c.c.parent_id,p.c.id,predicate=c.c.id>1)).order_by(p.c.id)).all()==[(1,1),(2,1),(3,0)]
        assert "SELECT count" in str(q)
